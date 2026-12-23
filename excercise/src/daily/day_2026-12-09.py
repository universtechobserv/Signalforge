# Daily practice 2026-12-09  level 1  (Chapter 2: operators, conversions, f-strings)
#
# The two questions for every conversion:
#   1. What's the RATE?      (how many small units make 1 big unit)
#   2. BIGGER or SMALLER?    going to a bigger unit -> divide, to a smaller unit -> multiply
# Then pick:  /  exact     //  whole units only     %  what's left over
#
# Units cancel like fractions. Write them next to the numbers:
#   5300 ms x (1 s / 1000 ms) = 5.3 s      ms on top and bottom cancel, s is left
#   wrong way: 5300 ms x (1000 ms / 1 s) = ms*ms/s   a nonsense unit means flip the rate
#
# Rules: use the variable names, never type the numbers in. Predict the answer in your head first.
# Run it:  python .\day_2026-12-09.py      The check block at the bottom tells you if you're right.

# ---- Task 1: An incident lasted some minutes. The report wants hours and minutes.
incident_min = 1368
# Make:
#   inc_hours = whole hours
#   inc_minutes = minutes left over
#   inc_hours_exact = hours as a decimal
# Then print (an f-string):
#   Incident lasted <inc_hours> h <inc_minutes> min (<inc_hours_exact:.2f> h)
#   (the <...> parts are your variables, with the format shown after the colon)
# Say it first (fill in before any code):
#   I have ____ and I want ____. The rate is ____ per ____.
#   So I (divide / multiply) by ____, because the number should go (down / up).

# your code for task 1 here
inc_hours = incident_min // 60
inc_minutes = incident_min % 60
inc_hours_exact = incident_min // 60
print(f"Incident lasted {inc_hours} h {inc_minutes} min {inc_hours_exact:.2f} ")





# ---- Task 2: A service handled some requests. You have the total time they took.
total_ms = 59_630
count = 544
# Make:
#   avg_ms = average milliseconds per request
#   total_s = the total time in seconds (exact)
#   whole_s = whole seconds only
#   left_ms = the milliseconds left over after the whole seconds
# Then print (an f-string):
#   Average <avg_ms:.1f> ms; total <whole_s> s and <left_ms> ms
#   (the <...> parts are your variables, with the format shown after the colon)
# Say it first (fill in before any code):
#   I have ____ and I want ____. The rate is ____ per ____.
#   So I (divide / multiply) by ____, because the number should go (down / up).

# your code for task 2 here
avg_ms = (total_ms / count ) 
total_s = total_ms / 1000
left_ms = total_ms % 1000
print(f"Incident lasted {avg_ms} , {total_s} , {left_ms}")




# ---- Task 3: An AI API charges per million requests. How much is a 30-day month?
requests_per_day = 1_884_461
price_per_million = 0.2
# Make:
#   per_month = requests in 30 days
#   millions = per_month in millions
#   monthly_cost = what the month costs
# Then print (an f-string):
#   <per_month:,> requests a month cost $<monthly_cost:.2f>
#   (the <...> parts are your variables, with the format shown after the colon)
# Say it first (fill in before any code):
#   I have ____ and I want ____. The rate is ____ per ____.
#   So I (divide / multiply) by ____, because the number should go (down / up).

# your code for task 3 here
per_month = 1_884_461 * 30
millions = per_month / 1000000
monthly_cost = millions * 0.2
print(f"per_month:{per_month}, requests a month cost ${monthly_cost:.2f}")

# ask (input gives text), convert with float(), divide, round to 1 decimal, print
requests = float(input("Requests: "))
seconds = float(input("Seconds: "))
rate = round (requests / seconds, 1) 
print (f"rate: {rate} per second")




# ---- Task 4: A server's uptime counter is in seconds. Turn it into days, hours and minutes.
uptime_s = 171_574
# Make:
#   days = whole days
#   hours = whole hours left after the days
#   minutes = whole minutes left after the days and hours
# Then print (an f-string):
#   Up <days> days, <hours> hours, <minutes> minutes
#   (the <...> parts are your variables, with the format shown after the colon)
# Say it first (fill in before any code):
#   I have ____ and I want ____. The rate is ____ per ____.
#   So I (divide / multiply) by ____, because the number should go (down / up).

# your code for task 4 here
days = (uptime_s // 86400)
hours = (uptime_s % 86400) // 3600
minutes = (uptime_s % 3600) // 60
print (f"up {days} days, {hours} hours, {minutes} minutes")



# ---- Check (don't edit). Uncomment when all tasks are done.
# def check(name, want):
#     got = globals().get(name)
#     ok = got is not None and abs(got - want) <= max(1e-6, abs(want) * 1e-6)
#     print(('ok    ' if ok else 'WRONG ') + name + ('' if ok else f'  got {got}, want {want}'))
# check('inc_hours', 22)
# check('inc_minutes', 48)
# check('inc_hours_exact', 22.8)
# check('avg_ms', 109.61397058823529)
# check('total_s', 59.63)
# check('whole_s', 59)
# check('left_ms', 630)
# check('per_month', 56533830)
# check('millions', 56.53383)
# check('monthly_cost', 11.306766000000001)
# check('days', 1)
# check('hours', 23)
# check('minutes', 39)
