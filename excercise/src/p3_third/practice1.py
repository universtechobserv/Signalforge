# Practice 1: built-in functions (course Chapter 4: functions are actions on data)
#
# A FUNCTION does something with the values you give it in brackets, and gives a value back:
#     answer = function_name(value)          e.g.  size = len("checkout")   -> 8
#
# Rules: use the functions on the variables below. Don't type the answers in.
# Run it with:  python .\practice1.py
# The check block at the bottom prints ok or WRONG for each answer. It works even before you finish.

service = "checkout-api"
p50_ms = 182.4567              # typical latency
p99_ms = 911.25                # slowest 1% today
yesterday_p99_ms = 1043.8      # slowest 1% yesterday
error_count_text = "1300"      # read from a log file, so it's TEXT, not a number (see the quotes)
requests = 2_000_000

# ---- Part A: len()  (how many characters)
# Make:
#   name_length = how many characters are in service                 (12)
# Then print:
#   Service name has 12 characters

# your code for part A here
name_length = len(service)                     # len() counts characters: "checkout-api" has 12 (the - counts too)
print(f"Service name has {name_length} characters")


# ---- Part B: round()  (round(value) to a whole number, round(value, 1) to 1 decimal place)
# Make:
#   p50_rounded = p50_ms rounded to 1 decimal place                  (182.5)
#   p99_whole   = p99_ms rounded to a whole number                   (911)
# Then print:
#   p50 182.5 ms, p99 911 ms

# your code for part B here
p50_rounded = round(p50_ms, 1)                 # the second value says how many decimal places to keep
p99_whole = round(p99_ms)                      # no second value: round to a whole number (an int)
print(f"p50 {p50_rounded} ms, p99 {p99_whole} ms")


# ---- Part C: max() and min()  (give them several values, separated by commas)
# Make:
#   worst = the biggest of p50_ms, p99_ms and yesterday_p99_ms       (1043.8)
#   best  = the smallest of the same three                           (182.4567)

# your code for part C here
worst = max(p50_ms, p99_ms, yesterday_p99_ms)  # many values in, the biggest one back
best = min(p50_ms, p99_ms, yesterday_p99_ms)   # same values in, the smallest one back


# ---- Part D: abs(), and a function INSIDE a function
# abs() drops the minus sign: abs(-5) is 5.
# Make:
#   change_ms   = p99_ms minus yesterday_p99_ms                      (about -132.55: negative means faster)
#   change_size = the change without its minus sign, rounded to 2 decimal places   (132.55)
#                 hint: Python works from the inside out: round(abs(...), 2)
# Then print:
#   p99 improved by 132.55 ms

# your code for part D here
change_ms = p99_ms - yesterday_p99_ms          # 911.25 - 1043.8 = -132.549999... (computers store decimals slightly off)
change_size = round(abs(change_ms), 2)         # inside first: abs() gives 132.549999..., then round() gives 132.55
print(f"p99 improved by {change_size} ms")


# ---- Part E: type() and converting with int()
# type() tells you what kind of value something is. Text is "str", whole numbers are "int".
# You can't do maths on text: "1300" / 2_000_000 is an error. Convert it first.
# Make:
#   kind_before = the type of error_count_text                      (str)
#   errors      = error_count_text converted to a whole number      (1300)
#   kind_after  = the type of errors                                (int)
#   error_rate  = errors / requests                                 (0.00065)
# Then print:
#   Before: <class 'str'>, after: <class 'int'>, error rate 0.065%

# your code for part E here
kind_before = type(error_count_text)           # <class 'str'>: it has quotes, so it's text
errors = int(error_count_text)                 # int() turns the text "1300" into the number 1300
kind_after = type(errors)                      # <class 'int'>: now maths works
error_rate = errors / requests                 # 1300 / 2000000 = 0.00065
print(f"Before: {kind_before}, after: {kind_after}, error rate {error_rate:.3%}")   # :.3% = x100, 3 decimals, % sign


# ---- Part F: str()  (the other way: number -> text)
# + joins text to text. "Errors: " + 1300 is an error (text + number). Convert the number first.
# Make (with + and str(), NOT an f-string, so you see why str() exists):
#   label = "Errors: " joined to errors                              ("Errors: 1300")
# Then print label.

# your code for part F here
label = "Errors: " + str(errors)               # str() turns 1300 into "1300", so + joins text to text
print(label)


# ================= check block: don't edit below this line =================
def check(name, want):
    got = globals().get(name, "<not made yet>")
    ok = got == want if not isinstance(want, float) else isinstance(got, (int, float)) and abs(got - want) < 1e-9
    print(("ok    " if ok else "WRONG ") + name + ("" if ok else f"   want {want!r}, you have {got!r}"))


print("\n---- check ----")
check("name_length", 12)
check("p50_rounded", 182.5)
check("p99_whole", 911)
check("worst", 1043.8)
check("best", 182.4567)
check("change_size", 132.55)
check("kind_before", str)
check("errors", 1300)
check("kind_after", int)
check("error_rate", 0.00065)
check("label", "Errors: 1300")
