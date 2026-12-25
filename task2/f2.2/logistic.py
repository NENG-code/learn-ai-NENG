
import numpy as np
import matplotlib.pyplot as plt

# 定义 Logistic 函数
def logistic(x):
    return 1 / (1 + np.exp(-x))

# 设置 x 的取值范围
x = np.linspace(-10, 10, 500)

# 计算函数值
y = logistic(x)

# 绘制图像
plt.plot(x, y, label='Logistic Function')

# 设置标题和坐标轴
plt.title('Logistic Function')
plt.xlabel('x')
plt.ylabel('f(x)')

# 显示图例和网格
plt.legend()
plt.grid(True)

# 显示图像
plt.show()
