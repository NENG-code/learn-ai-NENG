import numpy as np

data_matrix = np.arange(100).reshape(10, 10)

print("原始矩阵：")
print(data_matrix)

zhongxin = data_matrix[3:7, 3:7]

print("\n中心4×4子矩阵：")
print(zhongxin)

data_matrix[data_matrix > 75] = 0

print("\n条件筛选后：")
print(data_matrix)

data_matrix = data_matrix.astype(float)
data_matrix *= 0.8

print("\n缩放后的矩阵：")
print(data_matrix)

zuida = np.max(data_matrix)
suoyin = np.argmax(data_matrix)
hang, lie = np.unravel_index(suoyin, data_matrix.shape)

print("\n最大值：", zuida)
print("所在行：", hang)
print("所在列：", lie)