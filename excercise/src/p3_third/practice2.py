# Practice 2: methods, functions that belong to a value (course Chapter 4)
#
# A METHOD is written with a DOT after the value:   value.method()
#     "CheckOut".lower()    -> "checkout"
#     "  42  ".strip()      -> "42"
#
# Function vs method:   len(text)  puts the value IN the brackets
#                       text.lower()  puts the value BEFORE the dot
# Methods never change the original text: they give you back a NEW text. Save it in a variable.
#
# Rules: use methods on the variables below. Don't type the answers in.
# Run it with:  python .\practice2.py

raw_service = "  Checkout-API  "      # copied from a config file, with extra spaces
log_line = "ERROR payment timeout after 3000 ms; ERROR retry failed"

# ---- Part A: .strip() and .lower()
# Make:
#   clean      = raw_service without the spaces at both ends           ("Checkout-API")
#   lower_name = clean in lower case                                   ("checkout-api")
#   service    = BOTH steps in ONE line, methods chained left to right ("checkout-api")
#                hint: raw_service.strip().lower()   (the second dot works on what the first gave back)
# Then print:
#   [Checkout-API] -> [checkout-api]

# your code for part A here
clean = raw_service.strip()
lower_name = raw_service.strip().lower()
service = raw_service.strip().lower()

print(f"{clean} -> {lower_name}")



# ---- Part B: .upper()
# Make:
#   shout = service in capitals                                        ("CHECKOUT-API")

# your code for part B here

shout = clean.upper()
print(shout)


# ---- Part C: .count() and .find()  (methods can take a value in their brackets too)
# Make:
#   error_words = how many times "ERROR" appears in log_line           (2)
#   where       = the position where "timeout" starts in log_line      (14)
#                 (positions count from 0: the "E" of ERROR is position 0)
# Then print:
#   2 errors; "timeout" starts at position 14

# your code for part C here
error_words = log_line.count("ERROR")
where= log_line.find("timeout")
#timeout="timeout"
print(f"{error_words} errors; timeout starts at position{where}")


# ---- Part D: .replace(), .startswith(), .endswith()
# Make:
#   softer     = log_line with every "ERROR" replaced by "WARN"
#                ("WARN payment timeout after 3000 ms; WARN retry failed")
#   is_error   = does log_line start with "ERROR"?                     (True)
#   ends_in_ms = does log_line end with "ms"?                          (False)
# Then print softer.

# your code for part D here
is_error= log_line.startswith("ERROR")
ends_in_ms= log_line.endswith("ms")
softer = log_line.replace("ERROR","WARN")

print(softer)



# ---- Part E: methods + an f-string = a prompt for your AI model
# Make:
#   prompt = an f-string that gives exactly:
#   "Service checkout-api had 2 errors. Explain this log line: error payment timeout after 3000 ms; error retry failed"
#   (use service, error_words, and log_line with a method that makes it lower case, inside the { })
# Then print prompt.
log_lower = log_line.lower()
# your code for part E here
prompt = f"""Service {lower_name} had 2 errors. Explain this log line: {log_lower}"""




# ================= check block: don't edit below this line =================
def check(name, want):
    got = globals().get(name, "<not made yet>")
    ok = got == want and type(got) is type(want)
    print(("ok    " if ok else "WRONG ") + name + ("" if ok else f"   want {want!r}, you have {got!r}"))


print("\n---- check ----")
check("clean", "Checkout-API")
check("lower_name", "checkout-api")
check("service", "checkout-api")
check("shout", "CHECKOUT-API")
check("error_words", 2)
check("where", 14)
check("softer", "WARN payment timeout after 3000 ms; WARN retry failed")
check("is_error", True)
check("ends_in_ms", False)
check("prompt", "Service checkout-api had 2 errors. Explain this log line: "
                "error payment timeout after 3000 ms; error retry failed")
check("raw_service", "  Checkout-API  ")      # still the same: methods don't change the original
