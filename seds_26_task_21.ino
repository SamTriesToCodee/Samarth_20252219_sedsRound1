#include <Adafruit_LiquidCrystal.h>
Adafruit_LiquidCrystal lcd_1(0);

const int buttonPin = 8;
const int buzzerPin = 12;
const int ledPin = 13;
const int lightPin = A0;
const int pingPin = A1; 

enum State {
  OPEN_SEA,
  ANCHOR_DROPPED,
  STORM,
  CHARYBDIS,
  WRECKED
};

State currentState = OPEN_SEA;
State lastState = WRECKED; // Set to a different state initially to force the first LCD update

bool anchorDropped = false;
bool lastButtonState = LOW; 
unsigned long dangerStartTime = 0;
unsigned long blinkTimer = 0;
bool ledState = LOW;

void setup() {
  pinMode(buttonPin, INPUT); 
  pinMode(buzzerPin, OUTPUT);
  pinMode(ledPin, OUTPUT);
  pinMode(lightPin, INPUT);
  Serial.begin(9600);

  lcd_1.begin(16, 2);

  // Draw the initial state to the screen
  updateLCD();
}

void loop() {
  // If WRECKED, halt all operations and wait for a simulation restart
  if (currentState == WRECKED) {
    digitalWrite(ledPin, LOW);
    digitalWrite(buzzerPin, LOW);
    return; // Skips the rest of the loop entirely
  }

  //  Read Inputs
  // Button logic (Toggle anchor on press)
  bool currentButtonState = digitalRead(buttonPin);
  if (currentButtonState == HIGH && lastButtonState == LOW) {
    anchorDropped = !anchorDropped;
    delay(50); //debounce
  }
  lastButtonState = currentButtonState;

  int lightVal = analogRead(lightPin);
  long distance = readDistance(pingPin);
  
  Serial.println(lightVal);

  // 3. Evaluate State Transitions
  if (anchorDropped) {
    currentState = ANCHOR_DROPPED;
  } else {
    // If the anchor was just lifted, reset to OPEN_SEA to evaluate current sensor data
    if (currentState == ANCHOR_DROPPED) {
      currentState = OPEN_SEA;
    }

    // Default state routing
    if (currentState == OPEN_SEA) {
      if (lightVal < 471) {
        currentState = STORM;
        dangerStartTime = millis(); 
      } else if (distance < 100) {
        currentState = CHARYBDIS;
        dangerStartTime = millis();
      }
    } 
    // Managing Storm State
    else if (currentState == STORM) {
      if (lightVal >= 471) {
        currentState = OPEN_SEA;
      } else if (millis() - dangerStartTime >= 5000) {
        currentState = WRECKED;
      }
    
    } 
    // Managing Charybdis State
    else if (currentState == CHARYBDIS) {
      if (distance >= 100) {
        currentState = OPEN_SEA;
      } else if (millis() - dangerStartTime >= 5000) {
        currentState = WRECKED;
      }
    }
  }

  // 4. Actuator Control
  if (currentState == STORM) {
    // Blink LED every 250 milliseconds
    if (millis() - blinkTimer >= 250) { 
      blinkTimer = millis();
      ledState = !ledState;
      digitalWrite(ledPin, ledState);
    }
    digitalWrite(buzzerPin, LOW); 
  } 
  else if (currentState == CHARYBDIS) {
    digitalWrite(ledPin, LOW); 
    digitalWrite(buzzerPin, HIGH); // Turn buzzer on
  } 
  else {
    // In OPEN_SEA or ANCHOR_DROPPED, keep outputs quiet
    digitalWrite(ledPin, LOW);
    digitalWrite(buzzerPin, LOW);
  }

  // 5. Update LCD Screen only if the state has changed (prevents flickering)
  if (currentState != lastState) {
    updateLCD();
    lastState = currentState;
  }
}

// --- Helper Functions ---

void updateLCD() {
  lcd_1.clear();
  lcd_1.setCursor(0, 0);
  switch (currentState) {
    case OPEN_SEA: lcd_1.print("OPEN SEA"); break;
    case ANCHOR_DROPPED: lcd_1.print("ANCHOR DROPPED"); break;
    case STORM: lcd_1.print("STORM"); break;
    case CHARYBDIS: lcd_1.print("CHARYBDIS"); break;
    case WRECKED: lcd_1.print("WRECKED"); break;
  }
}

// Function to read the 3-pin ultrasonic sensor using a single digital pin
long readDistance(int pin) {
  pinMode(pin, OUTPUT);
  digitalWrite(pin, LOW);
  delayMicroseconds(2);
  digitalWrite(pin, HIGH);
  delayMicroseconds(5);
  digitalWrite(pin, LOW);
  
  pinMode(pin, INPUT);
  long duration = pulseIn(pin, HIGH, 30000); // 30ms timeout prevents the simulation from hanging
  if (duration == 0) return 999; // If it times out, assume there is nothing in front of it
  
  return duration / 29 / 2; // Convert duration to centimeters
}