total_ms = 1250
count = 4
print(f"Average: {total_ms / count} ms")        # Average: 312.5 ms
print(f"Average: {total_ms / count:.0f} ms")    # Average: 312 ms   (:.0f = no decimals)
print(f"Errors: {0.0123:.1%}")                  # Errors: 1.2%      (:.1% = as a percentage, 1 decimal)


#Text and calculations together
#Four requests took total_ms = 1250 milliseconds in total, and count = 4. Make:

#average = the average time per request (312.5)
#whole_seconds = how many whole seconds are in total_ms (1)
#leftover_ms = the milliseconds left over after those whole seconds (250)
#squared = count to the power 2 (16)
#Use the operators: don't type the answers in. Then print this line with an f-string:
#Below answer to printed
#Average: 312.5 ms over 4 requests

average = total_ms / count
whole_seconds = total_ms // 1000
leftover_ms = total_ms % 1000
squared = count ** 2

print (f"Average: {average} ms over {count} rqeuests ")
print (f"leftover_ms {leftover_ms} are part of compete total_ms {total_ms}")