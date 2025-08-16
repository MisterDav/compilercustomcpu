import math

# Calculate sine and cosine and put them into signed 2 byte formatting
for x in range(128):
    rotation = (math.pi * 2 * x) / 128
    actual_value = math.sin(rotation)
    new_value = math.floor(actual_value * 32768)
    print(hex(new_value)[2:])