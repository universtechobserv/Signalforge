# Daily practice 2026-12-08  level 1  (Chapter 2: operators, conversions, f-strings)
#
# The two questions for every conversion:
#   1. What's the RATE?      (how many small units make 1 big unit)
#   2. BIGGER or SMALLER?    going to a bigger unit -> divide, to a smaller unit -> multiply
# Then pick:  /  exact     //  whole units only     %  what's left over
#
# Rules: use the variable names, never type the numbers in. Predict the answer in your head first.
# Run it:  python .\day_2026-12-08.py      The check block at the bottom tells you if you're right.

# ---- Task 1: How big is a log file?
# 1 KiB = 1024 bytes, 1 MiB = 1024 KiB.
lines = 8_889_381
bytes_per_line = 138
# Make:
#   total_bytes = size of the file in bytes
#   kib = size in KiB
#   mib = size in MiB
# Then print (an f-string):
#   Log is <mib:.1f> MiB
#   (the <...> parts are your variables, with the format shown after the colon)

# your code for task 1 here
total_bytes = lines * bytes_per_line
kib = total_bytes/1024
mib = kib /1024
print(f"{total_bytes}, {kib}, Log is {mib:.1f} MiB")


# ---- Task 2: A server's uptime counter is in seconds. Turn it into days, hours and minutes.
uptime_s = 410_918
# Make:
#   days = whole days
#   hours = whole hours left after the days
#   minutes = whole minutes left after the days and hours
# Then print (an f-string):
#   Up <days> days, <hours> hours, <minutes> minutes
#   (the <...> parts are your variables, with the format shown after the colon)

# your code for task 2 here

days = uptime_s // 86400
hours = (uptime_s % 86400) // 3600
minutes = (uptime_s % 3600) // 60
print (f"up {days} days, {hours} hours, {minutes} minutes")


# ---- Task 3: An AI API charges per million requests. How much is a 30-day month?
requests_per_day = 1_845_576
price_per_million = 0.4
# Make:
#   per_month = requests in 30 days
#   millions = per_month in millions
#   monthly_cost = what the month costs
# Then print (an f-string):
#   <per_month:,> requests a month cost $<monthly_cost:.2f>
#   (the <...> parts are your variables, with the format shown after the colon)
per_month = requests_per_day * 30
millions = per_month /1000000 
monthly_cost = millions * price_per_million
print(f"{per_month:} requests a month cost ${monthly_cost:.2f}")

# your code for task 3 here
per_month = requests_per_day * 30
millions = per_month /1000000 
monthly_cost = millions * price_per_million
print(f"{per_month:} requests a month cost ${monthly_cost:.2f}")

# ---- Task 4: An incident lasted some minutes. The report wants hours and minutes.
incident_min = 778
# Make:
#   inc_hours = whole hours
#   inc_minutes = minutes left over
#   inc_hours_exact = hours as a decimal
# Then print (an f-string):
#   Incident lasted <inc_hours> h <inc_minutes> min (<inc_hours_exact:.2f> h)
#   (the <...> parts are your variables, with the format shown after the colon)

# your code for task 4 here
inc_hours = 778//60
inc_minutes = incident_min % 60 
inc_hours_exact = 778 / 60
print(f"Incident lasted{inc_hours} h {inc_minutes} min {inc_hours_exact:.2f}h")


# ---- Check (don't edit). Uncomment when all tasks are done.
# def check(name, want):
#     got = globals().get(name)
#     ok = got is not None and abs(got - want) <= max(1e-6, abs(want) * 1e-6)
#     print(('ok    ' if ok else 'WRONG ') + name + ('' if ok else f'  got {got}, want {want}'))
# check('total_bytes', 1226734578)
# check('kib', 1197982.986328125)
# check('mib', 1169.9052600860596)
# check('days', 4)
# check('hours', 18)
# check('minutes', 8)
# check('per_month', 55367280)
# check('millions', 55.36728)
# check('monthly_cost', 22.146912)
# check('inc_hours', 12)
# check('inc_minutes', 58)
# check('inc_hours_exact', 12.966666666666667)
