# Practice 2: network throughput and an error budget (Chapter 2: operators and f-strings)
#
# Rules: use the operators on the variables below. Don't type the answers in.
# Run it with:  python .\practice2.py
# The check block at the bottom tells you if you're right. Don't edit it.

bytes_sent = 7_500_000_000     # the _ is only for reading; Python ignores it: this is 7500000000
seconds = 600                  # over 10 minutes
requests = 2_000_000
errors = 1_300
slo = 0.999                    # the target: 99.9% of requests must succeed

# ---- Part A: throughput
# 1 megabyte (MB) = 1_000_000 bytes. 1 byte = 8 bits. 1 megabit (Mb) = 1_000_000 bits.
# Make:
#   bytes_per_s  = bytes sent per second                          (12500000.0)
#   mb_per_s     = megabytes per second                           (12.5)
#   mbit_per_s   = megabits per second (bytes -> bits first!)     (100.0)
# Then print:
#   Throughput: 12.5 MB/s = 100 Mbit/s
# (use :.0f for the megabits so it shows 100, not 100.0)



# your code for part A here
bytes_per_s = 7_500_000_000/600
mb_per_s = bytes_per_s/1000000

mbit_per_s = mb_per_s * 8

print (f"{bytes_per_s},{mb_per_s},{mbit_per_s}")


# ---- Part B: error budget
# Make:
#   error_rate      = errors as a fraction of requests              (0.00065)
#   allowed_errors  = how many errors the SLO allows: requests * (1 - slo)    (about 2000)
#   budget_used     = errors as a fraction of allowed_errors        (about 0.65)
# Then print (use :.3% for the error rate, :.0f for allowed, :.0% for budget used):
#   Error rate 0.065%, allowed 2000 errors, budget used 65%

# your code for part B here
error_rate =  errors / requests
allowed_errors = requests * (1 - slo)
budget_used = errors / allowed_errors
print (f"{bytes_per_s},{mb_per_s},{mbit_per_s},{error_rate:.3%},{allowed_errors:.0f},{budget_used:.0%}")


# ---- Part C: powers of two
# Memory is often counted in powers of 2: 1 KiB = 2 ** 10 bytes.
# Make:
#   kib = 2 to the power 10                                       (1024)
#   mib = kib to the power 2  (that's 2 ** 20)                    (1048576)
# Print:
#   1 KiB = 1024 bytes, 1 MiB = 1048576 bytes
kib = 2 ** 10
# your code for part C here
print (f"{kib }")


# ================= check block: don't edit below this line =================
#assert bytes_per_s == 12_500_000, f"bytes_per_s should be 12500000.0, you have {bytes_per_s}"
#assert mb_per_s == 12.5, f"mb_per_s should be 12.5, you have {mb_per_s}"
#assert mbit_per_s == 100, f"mbit_per_s should be 100.0 (did you multiply by 8?), you have {mbit_per_s}"
#assert error_rate == 0.00065, f"error_rate should be 0.00065, you have {error_rate}"
#assert round(allowed_errors) == 2000, f"allowed_errors should be about 2000, you have {allowed_errors}"
#assert round(budget_used, 2) == 0.65, f"budget_used should be about 0.65, you have {budget_used}"
#assert kib == 1024 and mib == 1048576, f"kib and mib should be 1024 and 1048576, you have {kib} and {mib}"
#print("All correct")
