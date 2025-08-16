import sys
import os
import conv_bin

opcodes = {
    "ldi": 0x00,
    "ld": 0x10,
    "st": 0x20,
    "push": 0x30,
    "pop": 0x40,
    "mov": 0x50,
    "and": 0x60,
    "or": 0x70,
    "xor": 0x80,
    "not": 0x90,
    "lsr": 0xA0,
    "rsr": 0xB0,
    "add": 0xC0,
    "jmp": 0xD0,
    "je": 0xE0,
    "halt": 0xF0
}

register_order = {
    "a": 0,
    "b": 1,
    "c": 2,
    "d": 3
}
imm8_opcodes = ["ldi"]
imm16_opcodes = ["ld", "st", "jmp", "je"]
jump_opcodes = ["je", "jmp"]

read_opcodes = ["st", "push"]
write_opcodes = ["ldi", "ld", "pop", "and", "or", "xor", "not", "lsr", "rsr", "add"]
hybrid_opcode = "mov"


def convert_number(number:str):
    if number[0] == "$":
        return int(number[1::])
    elif number[0] == "#":
        return int(number[1::], 16)
    elif number[0] == "%":
        return int(number[1::], 2)
    else:
        return number                               # If cannot be converted into a number, then it's likely a label

bytecode = []   
labels = {}
constants = {}
raw = open(sys.argv[1], "r").readlines()

for lines in raw:
    if lines == "\n": continue
    arguments = list(filter(None, lines.replace("\n", "").split(" ")))
    sub_arguments = None 
    if len(arguments) == 0: continue

    if "." in arguments[0]:
        a = arguments[0].split(".")
        arguments[0] = a[0]
        sub_arguments = a[1]

    if arguments[0] in opcodes.keys():
        # Retrieves the opcode from the dictionary
        opcode_decoded = opcodes[arguments[0]]
        if type(opcode_decoded) == int:             # Check if it's an integer
            
            bitmask = 0
            if sub_arguments != None:
                if arguments[0] in write_opcodes:
                    bitmask = register_order[sub_arguments[0]] << 2
                elif arguments[0] in read_opcodes:
                    bitmask = register_order[sub_arguments[0]]
                elif arguments[0] == hybrid_opcode:
                    bitmask = (register_order[sub_arguments[1]] << 2) | register_order[sub_arguments[0]]

            bytecode.append(opcode_decoded | bitmask) # And add as-is
        elif type(opcode_decoded) == list:          # Or if it's a list
            for x in opcode_decoded:                # And add every item from that list
                bytecode.append(x)

        if arguments[0] in imm8_opcodes: 

            if arguments[1] in constants.keys():
                arguments[1] = constants[arguments[1]]

            if len(arguments) < 2:
                exit(f"Must have imm8 arguments for {arguments[0]} instruction.")

            full = convert_number(arguments[1])     # Convert the operand to an imm8
            if type(full) == str:
                exit(f"Labels ({full}) can only be used in place of imm16")
            if full < 0 or full > 0xFF:            # Make sure the value is within range
                exit(f"{arguments[0]} imm8 - imm8 {arguments[1]} cannot be less than zero or greater than 0xFF")
            bytecode.append(full & 0xFF)            # Then add it

        elif arguments[0] in imm16_opcodes:
            if arguments[1] in constants.keys():
                arguments[1] = constants[arguments[1]]

            full = convert_number(arguments[1])     # Convert the operand to an imm16

            if type(full) == int:
                if full < 0 or full > 0xFFFF:          # Make sure the value is within range
                    exit(f"{arguments[0]} imm16 - imm16 {arguments[1]} cannot be less than zero or greater than 0xFFFF")

                bytecode.append(( (full) & 0xFF00) >> 8)   # Then add them
                bytecode.append( (full) & 0x00FF)
            
            elif type(full) == str:
                bytecode.append(full)                   # Save the label for later.
                bytecode.append(0x00)                   # And also some blank data.

    elif arguments[0] == "label": 
        labels[arguments[1]] = 0x8000 + len(bytecode)
    elif arguments[0] == "org": 

        full = convert_number(arguments[1])

        # Check if the number is in range.
        if full < 0 or full > 0xFFFF: exit(f"ORG location ({hex(full)}) must be within 0x8000 - 0xFFFF")

        # Checks the amount of zeroes to add.
        amount_to_add = full - len(bytecode) - 0x8000

        # Makes sure no existing data is going to be overwritten
        if amount_to_add < 0: exit(f"ORG location ({hex(full)}) cannot overwrite any existing data")

        # Then adds the zeroes.
        for x in range(amount_to_add): bytecode.append(0x00)
    elif arguments[0] == "byte":
        for x in arguments[1::]:
            number = convert_number(x)
            if number < 0 or number > 0xFF:
                exit(f"Bytes ({hex(number)}) sequence must be between 0x00 - 0xFF")
            
            bytecode.append(number)
    elif arguments[0] == "long":
        for x in arguments[1::]:
            number = convert_number(x)
            if number < 0 or number > 0xFFFF:
                exit(f"Bytes ({hex(number)}) sequence must be between 0x00 - 0xFFFF")
            
            bytecode.append((number & 0xFF00) >> 8)
            bytecode.append(number & 0x00FF)
    elif arguments[0] == "equ":
        constants[arguments[1]] = arguments[2]
    else:
        exit(f"Unknown token '{arguments[0]}'")

for x in range(len(bytecode)):

    if type(bytecode[x]) == str and bytecode[x] in labels.keys():
        number = labels[bytecode[x]]
        bytecode[x] = (number & 0xFF00) >> 8
        bytecode[x+1] = number & 0xFF

    elif type(bytecode[x]) == str and not bytecode[x] in labels.keys():
        exit(f"Unknown label {bytecode[x]}")

remaining_bytes = 0x8000 - len(bytecode)
if remaining_bytes < 0:
    exit("File size exceeds 32kb limit. Try optimizing your code! :nerd_emoji:")
for x in range(remaining_bytes):
    bytecode.append(0)

open("main.bin", "wb").write(bytearray(bytecode))
conv_bin.bin2logisim("main.bin", "out.bin")