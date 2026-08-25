# Samarth_20252219_sedsRound1

https://www.tinkercad.com/things/74yV3vLthRa-seds-26-task-2?sharecode=JY-2FoM2fHEOuUVtNIu1wHXsCXWQlGK6YFJ1SJhBUH4 
tinkercad task 2 file.

## explanation of code of task 1:

-> reads the csv file to a pandas table. it then loops to the csv headers converts to lower case and checks for keywords given by us in the program. it also adds time column if it doesnt exist. it also checks for error data in depth column
now we use Hampel filter in our code to remove massive spiked which may be an error due to the sensor. (it checks 7 data points for abnormalities). if a data is abnormal it is deleted.
taking inspiration from trading there is also a EMA (exponential moving average) and is weighted to the recent points. this smooths the curve

-> for displaying the output i have added 2 tables. one moving at real time (1 second per data point) and other which shows the data as a whole. i did this since the table showing real time was quite slow and all the data wasnt able to be deduced by just looking at the graph.

-> also added a safe depth metres to the graphs

-> plotting and animation done by matplotlib

## explanation of code of task 2:

-> connected pins and made variables as needed.
-> defined new states by using enumerations.
-> defined the current states of needed variables 

-> checks if state is wrecked. if it is true then return

-> single press button code for push button with slight debounce

->checks if anchor is dropped and only proceed to sensors if it isnt dropped.
using one state sensor in ( if statement ) and other sensor in (else if statement) we wont be checking the other sensor if either one had gone past the limit. 

->to check the exact middle of the phototransistor level, i used serial print to check min and max and just divide by 2 and put it in the condition.

->defined  functions like updateLCD to change screens and read distance in cm for the ultrasonic distance reader

-> the 5 second timer is kept by using millis()

