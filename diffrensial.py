import numpy as np
import math

def taylor_ln(x, n):
    """ln(x) funksiyasini x=1 atrofida n ta hadgacha qatorga yoyish"""
    res = 0
    for i in range(1, n + 1):
        term = ((-1)**(i-1) * (x - 1)**i) / i
        res += term
    return res

# Tekshirish
x_test = 1.2
n_terms = 5
exact = np.log(x_test)
approx = taylor_ln(x_test, n_terms)

print(f"x = {x_test} nuqtadagi natijalar:")
print(f"Analitik (aniq) yechim: {exact:.6f}")
print(f"Qator yordamida ({n_terms} ta had): {approx:.6f}")
print(f"Farq (xatolik): {abs(exact - approx):.6e}")