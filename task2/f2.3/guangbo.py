import numpy as np

points_A = np.random.randint(0, 100, size=(5, 2))
points_B = np.random.randint(0, 100, size=(8, 2))

print("points_A：")
print(points_A)

print("\npoints_B：")
print(points_B)

chaju = points_A[:, np.newaxis, :] - points_B[np.newaxis, :, :]

distance_matrix = np.sqrt(np.sum(chaju ** 2, axis=2))

print("\n距离矩阵：")
print(distance_matrix)

zuixiao = np.min(distance_matrix, axis=1)

print("\npoints_A中每个点的最小距离：")
print(zuixiao)

tiaojian = distance_matrix < 20
jieguo = np.any(tiaojian, axis=0)
suoyin = np.where(jieguo)[0]

print("\n距离小于20的points_B索引：")
print(suoyin)