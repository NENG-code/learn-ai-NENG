<script setup>
import { computed, onMounted, reactive, ref } from 'vue'

const todos = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 8
const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))
const filter = reactive({ status: 'all', q: '', tag: '' })
const form = reactive({ title: '', description: '', tag: '学习' })
const editingTag = ref(null)
const tagDraft = ref('')
const message = ref('')
const busy = ref(false)

async function request(url, options = {}) {
  const response = await fetch(url, { headers: { 'Content-Type': 'application/json' }, ...options })
  const data = response.status === 204 ? null : await response.json()
  if (!response.ok) throw new Error(data?.detail || '请求失败')
  return data
}

async function loadTodos() {
  busy.value = true
  try {
    const params = new URLSearchParams({ status: filter.status, page: String(page.value), page_size: String(pageSize) })
    if (filter.q.trim()) params.set('q', filter.q.trim())
    if (filter.tag) params.set('tag', filter.tag)
    const data = await request(`/api/todos?${params}`)
    todos.value = data.items
    total.value = data.total
  } catch (error) { message.value = error.message }
  finally { busy.value = false }
}

async function addTodo() {
  if (!form.title.trim()) return (message.value = '请先填写待办标题')
  try {
    await request('/api/todos', { method: 'POST', body: JSON.stringify(form) })
    form.title = ''; form.description = ''; form.tag = '学习'
    page.value = 1; message.value = '添加成功'; await loadTodos()
  } catch (error) { message.value = error.message }
}

async function setStatus(todo, status) {
  try { await request(`/api/todos/${todo.id}/status`, { method: 'PATCH', body: JSON.stringify({ status }) }); await loadTodos() }
  catch (error) { message.value = error.message }
}

async function saveTag(todo) {
  try {
    await request(`/api/todos/${todo.id}/tag`, { method: 'PATCH', body: JSON.stringify({ tag: tagDraft.value }) })
    editingTag.value = null; await loadTodos()
  } catch (error) { message.value = error.message }
}

async function removeTodo(todo) {
  if (!confirm(`确定逻辑删除「${todo.title}」吗？`)) return
  try { await request(`/api/todos/${todo.id}`, { method: 'DELETE' }); message.value = '已删除'; await loadTodos() }
  catch (error) { message.value = error.message }
}

async function bulkStatus(status) {
  const from_status = status === 'completed' ? 'pending' : 'completed'
  if (!confirm(`确定将当前所有${from_status === 'pending' ? '待办' : '已完成'}事项批量更新吗？`)) return
  try {
    const result = await request('/api/todos/bulk/status', { method: 'PATCH', body: JSON.stringify({ status, from_status }) })
    message.value = result.message + `（${result.affected} 条）`; await loadTodos()
  } catch (error) { message.value = error.message }
}

async function bulkDelete(scope) {
  const label = { all: '所有事项', pending: '所有待办事项', completed: '所有已完成事项' }[scope]
  if (!confirm(`确定逻辑删除${label}吗？此操作不可通过本页面撤销。`)) return
  try {
    const result = await request(`/api/todos?scope=${scope}`, { method: 'DELETE' })
    message.value = result.message + `（${result.affected} 条）`; page.value = 1; await loadTodos()
  } catch (error) { message.value = error.message }
}

function search() { page.value = 1; loadTodos() }
function changePage(next) { if (next < 1 || next > totalPages.value) return; page.value = next; loadTodos() }
onMounted(loadTodos)
</script>

<template>
  <main class="shell">
    <header class="hero">
      <div><p class="eyebrow">SIMPLE · CLEAR · PRODUCTIVE</p><h1>我的待办清单<span>✦</span></h1><p class="subtitle">把想做的事，一件一件完成。</p></div>
      <div class="hero-icon">✓</div>
    </header>

    <section class="panel add-panel">
      <h2>添加新事项</h2>
      <form @submit.prevent="addTodo">
        <input v-model="form.title" maxlength="200" placeholder="今天准备完成什么？" required />
        <textarea v-model="form.description" maxlength="2000" placeholder="补充描述（选填）" rows="2"></textarea>
        <div class="form-bottom"><select v-model="form.tag"><option>学习</option><option>生活</option><option>紧急</option><option>工作</option><option>其他</option></select><button class="primary">＋ 添加事项</button></div>
      </form>
    </section>

    <section class="toolbar">
      <div class="tabs"><button v-for="item in [{v:'all',t:'全部'},{v:'pending',t:'待办'},{v:'completed',t:'已完成'}]" :key="item.v" :class="{active:filter.status===item.v}" @click="filter.status=item.v;search()">{{ item.t }}</button></div>
      <div class="search"><input v-model="filter.q" @keyup.enter="search" placeholder="搜索事项关键词…" /><select v-model="filter.tag" @change="search"><option value="">全部标签</option><option>学习</option><option>生活</option><option>紧急</option><option>工作</option><option>其他</option></select><button @click="search">搜索</button></div>
    </section>

    <section class="panel list-panel">
      <div class="list-heading"><h2>事项列表 <span>{{ total }}</span></h2><span class="muted">第 {{ page }} / {{ totalPages }} 页</span></div>
      <div v-if="busy" class="empty">正在加载…</div>
      <div v-else-if="todos.length===0" class="empty"><div>☁</div>还没有找到事项，添加一条开始吧。</div>
      <article v-for="todo in todos" :key="todo.id" class="todo-row" :class="{done:todo.is_completed}">
        <button class="check" :aria-label="todo.is_completed?'设为待办':'设为完成'" @click="setStatus(todo,todo.is_completed?'pending':'completed')">{{ todo.is_completed ? '✓' : '' }}</button>
        <div class="todo-content"><div class="todo-title">{{ todo.title }}</div><p v-if="todo.description">{{ todo.description }}</p><div class="meta"><span class="tag" :class="'tag-'+todo.tag">{{ todo.tag }}</span><span>#{{ todo.id }}</span></div></div>
        <div class="actions"><button title="修改标签" @click="editingTag=todo.id;tagDraft=todo.tag">标签</button><button class="danger-text" title="删除" @click="removeTodo(todo)">删除</button></div>
        <div v-if="editingTag===todo.id" class="tag-editor"><input v-model="tagDraft" maxlength="50" placeholder="输入新标签" @keyup.enter="saveTag(todo)"/><button @click="saveTag(todo)">保存</button><button @click="editingTag=null">取消</button></div>
      </article>
      <div class="pagination"><button :disabled="page<=1" @click="changePage(page-1)">上一页</button><span>{{ page }} / {{ totalPages }}</span><button :disabled="page>=totalPages" @click="changePage(page+1)">下一页</button></div>
    </section>

    <section class="panel management"><h2>批量管理</h2><div class="management-buttons"><button @click="bulkStatus('completed')">将所有待办设为已完成</button><button @click="bulkStatus('pending')">将所有已完成设为待办</button><button class="danger-outline" @click="bulkDelete('pending')">删除所有待办</button><button class="danger-outline" @click="bulkDelete('completed')">删除所有已完成</button><button class="danger-outline" @click="bulkDelete('all')">删除所有事项</button></div></section>
    <p v-if="message" class="notice" @click="message=''">{{ message }} <span>×</span></p>
    <footer>AI TODO LIST · FastAPI + Vue 3 · 删除采用逻辑删除</footer>
  </main>
</template>
