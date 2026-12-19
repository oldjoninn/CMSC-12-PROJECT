
N = int(input("Enter N: "))
largest = 0 

for i in range(N):
    num = int(input("Enter number: "))
    if num > largest:
        temp = largest
        largest = num

print("The largest number is", largest)