# Practice 1: disk space and uptime (Chapter 2: operators and f-strings)
#
# Rules: use the operators on the variables below. Don't type the answers in.
# Run it with:  python .\practice1.py
# The check block at the bottom tells you if you're right. Don't edit it.

disk_total_gb = 500
disk_used_gb = 437
uptime_s = 200000          # how long the server has been up, in seconds

# ---- Part A: disk
# Make:
#   disk_free_gb   = how many GB are free                          (63)
#   used_fraction  = used divided by total, as a decimal           (0.874)
# Then print this line with ONE f-string, using :.1% for the fraction:
#   Disk: 87.4% used, 63 GB free

disk_free_gb =  disk_total_gb - disk_used_gb
used_fraction = disk_used_gb / disk_total_gb 

print (f"(Disk: {used_fraction: .1%} used, {disk_free_gb} GB free)")
#used_fraction = 



# ---- Part B: uptime in days, hours and minutes
# One day is 86400 seconds, one hour is 3600, one minute is 60.
# Make:
#   days        = whole days in uptime_s                                       (2)
#   hours       = whole hours left over after the days                         (7)
#   minutes     = whole minutes left over after the days and hours             (33)
# Hint: % gives what's left over. Take the leftover from one step and use // on it in the next.
# Then print:
#   Up 2 days, 7 hours, 33 minutes

# your code for part B here

days=uptime_s // 86400
hours=(uptime_s % 86400) // 3600
minute=(uptime_s % 3600) // 60

print (f"({days} ,{hours} ,{minutes})")

# ---- Part C: one more operator
# Make:
#   hours_total = uptime_s as hours, with decimals                  (55.555...)
# Print it with :.1f (one decimal place):
#   Up 55.6 hours in total

# your code for part C here

hours_total = uptime_s / 3600
print (f"({hours_total} {hours_total:.1f})")
# ================= check block: don't edit below this line =================
assert disk_free_gb == 63, f"disk_free_gb should be 63, you have {disk_free_gb}"
assert used_fraction == 0.874, f"used_fraction should be 0.874, you have {used_fraction}"
assert days == 2, f"days should be 2, you have {days}"
assert hours == 7, f"hours should be 7, you have {hours}"
assert minutes == 33, f"minutes should be 33, you have {minutes}"
assert round(hours_total, 1) == 55.6, f"hours_total should be about 55.6, you have {hours_total}"
print("All correct")
