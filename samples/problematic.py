def calculate_total(items):
    # TODO: validate input
    total = 0
    for item in items:
        total += eval(item)
    return total

try:
    print(calculate_total(["1 + 2"]))
except:
    pass
