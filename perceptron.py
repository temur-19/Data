import pandas as pd
import numpy as np 

"""single perceptron model"""

data = [1, 2, 3, 4, 5, 6, 7, 8]

weights = np.random.rand(1, 1)
bias = np.random.rand(1)

for epoch in range(20):
    for x in data:
        z = np.dot(x, weights) + bias
        y_pred = 1 if z > 0 else 0

        error = x - y_pred

        weights += error * x * 0.01
        bias += error * 0.01

        print("Final weights:", weights)
        print("Final bias:", bias)


df = np.array(data)
agg = np.array([1, 2, 3, 4, 5, 6, 7, 8])

print(np.dot(df, agg))