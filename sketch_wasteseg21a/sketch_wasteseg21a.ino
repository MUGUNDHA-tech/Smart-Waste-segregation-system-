#include <Servo.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

Servo sorter;

int irSensor = 2;      
int pnpSensor = 3;     

int posIdle  = 45;      
int posLeft  = 0;       
int posRight = 90;      

void setup() {

  pinMode(irSensor, INPUT);
  pinMode(pnpSensor, INPUT);

  sorter.attach(9);
  sorter.write(posIdle);

  Serial.begin(9600);

  if(!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) { 
    Serial.println("OLED FAILED");
    for(;;);
  }
  display.clearDisplay();
  display.setTextSize(2);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0,10);
  display.println("SYSTEM ON");
  display.display();
  delay(2000);
}

void showMessage(String msg) {
  display.clearDisplay();
  display.setTextSize(2);
  display.setCursor(0,10);
  display.println(msg);
  display.display();
}

void loop() {

  int ir = digitalRead(irSensor);
  int pnp = digitalRead(pnpSensor);

  bool objectDetected = (ir == LOW);

  if (objectDetected) {

    // METAL WASTE
    if (pnp == HIGH) {
      Serial.println("METAL detected");
      showMessage("METAL");
      sorter.write(posLeft);
      delay(2000);
      sorter.write(posIdle);
      delay(2000);
    }

    // DRY WASTE
    else {
      Serial.println("DRY detected");
      showMessage("DRY");
      sorter.write(posRight);
      delay(2000);
      sorter.write(posIdle);
      delay(2000);
    }
  }

  else {
    sorter.write(posIdle);
    showMessage("Place your waste");
  }

  delay(2000);
}
