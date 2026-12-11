
import pandas as pd

instructions = 2200

alu_percent = 55
ldur_percent = 15
stur_percent = 15
branch_percent = 15

single_clock = 12

alu_count = instructions * alu_percent / 100
ldur_count = instructions * ldur_percent / 100
stur_count = instructions * stur_percent / 100
branch_count = instructions * branch_percent / 100

print("INSTRUKSIYALAR SONI")
print("ALU:", alu_count)
print("LDUR:", ldur_count)
print("STUR:", stur_count)
print("Branch:", branch_count)

alu_cpi = 4
ldur_cpi = 5
stur_cpi = 4
branch_cpi = 3

average_cpi = (
    (alu_percent / 100) * alu_cpi +
    (ldur_percent / 100) * ldur_cpi +
    (stur_percent / 100) * stur_cpi +
    (branch_percent / 100) * branch_cpi
)

print("\nO'RTACHA CPI")
print("Average CPI:", average_cpi)

alu_cycles = alu_count * alu_cpi
ldur_cycles = ldur_count * ldur_cpi
stur_cycles = stur_count * stur_cpi
branch_cycles = branch_count * branch_cpi

total_cycles = (
    alu_cycles + ldur_cycles +
    stur_cycles + branch_cycles
)

print("\nJAMI TAKTLAR")
print("ALU:", alu_cycles)
print("LDUR:", ldur_cycles)
print("STUR:", stur_cycles)
print("Branch:", branch_cycles)
print("Total cycles:", total_cycles)

single_time = instructions * single_clock

print("\nSINGLE-CYCLE")
print("Takt davri:", single_clock)
print("Bajarilish vaqti:", single_time)

multi_clock = single_clock / 5

if multi_clock is not None:
    multi_time = total_cycles * multi_clock
    print("\nMULTI-CYCLE")
    print("Takt davri:", multi_clock)
    print("Bajarilish vaqti:", multi_time)
else:
    print("\nMULTI-CYCLE")

data = {
    "Instruction Type": ["ALU", "LDUR", "STUR", "Branch"],
    "Count": [alu_count, ldur_count, stur_count, branch_count],
    "CPI": [alu_cpi, ldur_cpi, stur_cpi, branch_cpi],
    "Total Cycles": [
        alu_cycles,
        ldur_cycles,
        stur_cycles,
        branch_cycles
    ]
}

df = pd.DataFrame(data)

print("\nINSTRUCTION ANALYSIS")
print(df.to_string(index=False))

df.to_csv("dgbf/natijalar.csv", index=False)

print("\nNatijalar natijalar.csv fayliga saqlandi.")
