# Practice 3: input(), asking the person running the program (course Chapter 4)
#
# input("question ") shows the question, waits for typing, and gives back what was typed
# ALWAYS AS TEXT, even when they type a number:
#     typed = input("Requests: ")      # they type 36000  ->  typed is the TEXT "36000"
#     requests = float(typed)          # now it's the NUMBER 36000.0
# Or in one line:  requests = float(input("Requests: "))
#
# There's no automatic check here, because the answers depend on what you type.
# Run it with:  python .\practice3.py   and type the "Try it with" values below.

# ---- Build a request-rate calculator that asks for its numbers
#
# 1. Ask for the service name. Clean it with .strip().lower() so "  Checkout " becomes "checkout".
#    name it: service
# 2. Ask for the number of requests, converted to a number (float).
#    name it: requests
# 3. Ask for the window in seconds, converted to a number (float).
#    name it: seconds
# 4. Make:
#      rate = requests per second
#      rate_per_min = requests per minute
# 5. Print exactly this shape (round the rates to 1 decimal place with round()):
#      checkout: 120.0 req/s, 7200.0 req/min
#
# Try it with:   "  Checkout "   36000   300     -> checkout: 120.0 req/s, 7200.0 req/min
# Then with:     "PAYMENTS"      1500    60      -> payments: 25.0 req/s, 1500.0 req/min

# your code here




# ---- Then break it on purpose (this is learning, not failing)
# a) Run it again and type   abc   for the requests. Read the last line of the error.
#    Which function couldn't do its job, and why?
# b) Remove float( ) from the requests line, run it, and type 36000.
#    Read the error. What two types is Python complaining about?
# Write your answers here as comments:
# a)
# b)
