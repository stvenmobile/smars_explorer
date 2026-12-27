/*
  smars_explorer - camera board sketch (Seeed XIAO ESP32S3 Sense)

  Serves a web page on your Wi-Fi with the live camera picture and driving controls, and passes the
  controls to the Inventor 2040 W over a serial link. The Inventor (src/robot.py) does the driving and
  all the safety checks; this board only relays.

    Web page:  http://smars.local  (or the IP address printed in the Serial Monitor)
    Video:     http://smars.local:81/stream   (one viewer at a time)

  Serial link to the Inventor (3.3 V, 115200 baud):
    XIAO D6 (TX, GPIO43)  ->  Inventor GP1 (RX)
    XIAO D7 (RX, GPIO44)  <-  Inventor GP0 (TX)
    XIAO GND              --  Inventor GND

  Messages (one per line), the same as in src/robot.py:
    to the robot:   D <x> <y>   drive, -100..100, about 20 a second while the page is open
                    M <1|2|3>   slow / normal / fast
                    H <0|1>     horn off / on
    from the robot: S <nearest_cm> <blocked 0|1> <mode>

  If the page stops sending (closed, phone asleep, Wi-Fi drop) this board sends "D 0 0" and then goes
  quiet, and the robot stops on its own 300 ms timeout as well.

  Arduino IDE settings: board "XIAO_ESP32S3", Tools > PSRAM: "OPI PSRAM", USB CDC On Boot: "Enabled".
  Copy secrets_example.h to secrets.h and put your Wi-Fi name and password in it (secrets.h is not
  committed to git).

  Uploading over Wi-Fi (OTA): after the first USB upload, the board shows up in Tools > Port as a
  network port ("smars at 192.168.x.x"). Pick it and press Upload; the IDE asks for OTA_PASSWORD.
  The robot is sent a stop first. Close the web page before uploading so the video isn't competing.
*/
#include <WiFi.h>
#include <ESPmDNS.h>
#include <ArduinoOTA.h>
#include "esp_camera.h"
#include "esp_http_server.h"

#if __has_include("secrets.h")
#include "secrets.h"
#else
#error "Copy secrets_example.h to secrets.h and fill in your Wi-Fi name and password"
#endif
#ifndef OTA_PASSWORD
#define OTA_PASSWORD ""                       // older secrets.h without one: add OTA_PASSWORD to it
#endif

// ---- settings ---------------------------------------------------------------------------------
const char *HOSTNAME = "smars";              // http://smars.local
const framesize_t FRAME_SIZE = FRAMESIZE_VGA; // 640x480; FRAMESIZE_QVGA (320x240) for a smoother picture
const int JPEG_QUALITY = 12;                  // 10 (better) .. 30 (smaller, faster)
const bool FLIP_VERTICAL = false;             // set these if the picture is upside down / mirrored
const bool MIRROR = false;
const int VIDEO_ROTATION = 270;               // 0, 90, 180 or 270: turns the picture on the web page
                                              // (270 = camera on its side in the camera mount)
const uint32_t SEND_EVERY_MS = 50;            // drive messages to the robot: 20 a second
const uint32_t PAGE_TIMEOUT_MS = 400;         // stop relaying if the page goes quiet this long
const uint32_t WIFI_WAIT_MS = 20000;          // then start its own access point instead
const bool ECHO_TO_USB = true;                // show messages in the Serial Monitor (changes only)
// ------------------------------------------------------------------------------------------------

// XIAO ESP32S3 Sense camera pins
#define PWDN_GPIO_NUM  -1
#define RESET_GPIO_NUM -1
#define XCLK_GPIO_NUM  10
#define SIOD_GPIO_NUM  40
#define SIOC_GPIO_NUM  39
#define Y9_GPIO_NUM    48
#define Y8_GPIO_NUM    11
#define Y7_GPIO_NUM    12
#define Y6_GPIO_NUM    14
#define Y5_GPIO_NUM    16
#define Y4_GPIO_NUM    18
#define Y3_GPIO_NUM    17
#define Y2_GPIO_NUM    15
#define VSYNC_GPIO_NUM 38
#define HREF_GPIO_NUM  47
#define PCLK_GPIO_NUM  13

#define ROBOT_TX 43   // D6
#define ROBOT_RX 44   // D7
#define USER_LED 21   // orange LED, on when LOW

// Set by the web handlers, used by loop() (all serial traffic happens in loop()).
volatile int webX = 0, webY = 0;
volatile uint32_t lastWebMs = 0;
volatile int pendingMode = 0;    // 0 = nothing to send
volatile int pendingHorn = -1;   // -1 = nothing to send

// From the robot's status messages.
volatile int robotNear = -1, robotBlocked = 0, robotMode = 0;
volatile uint32_t lastStatusMs = 0;

bool cameraOk = false;
volatile bool otaRunning = false;
bool apMode = false;
httpd_handle_t pageServer = NULL, streamServer = NULL;

// ------------------------------------------------------------------ web page
static const char PAGE[] PROGMEM = R"rawliteral(<!DOCTYPE html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, user-scalable=no">
<title>SMARS Explorer</title>
<style>
 body{margin:0;background:#111;color:#eee;font-family:system-ui,sans-serif;user-select:none;-webkit-user-select:none;touch-action:none}
 #wrap{max-width:900px;margin:0 auto;padding:8px;display:flex;flex-wrap:wrap;gap:10px;justify-content:center}
 #vbox{position:relative;width:100%;max-width:640px;aspect-ratio:4/3;background:#000;border-radius:10px;overflow:hidden}
 #vbox.side{max-width:420px;aspect-ratio:3/4}
 #video{position:absolute;top:50%;left:50%;width:100%;height:100%;object-fit:contain;transform:translate(-50%,-50%)}
 #vbox.side #video{width:133.34%;height:75%}
 #status{width:100%;max-width:640px;display:flex;justify-content:space-between;font-size:15px}
 .dot{display:inline-block;width:10px;height:10px;border-radius:50%;background:#c33;margin-right:6px}
 .ok{background:#3c3}
 #panel{display:flex;gap:18px;align-items:center;justify-content:center;flex-wrap:wrap}
 #pad{width:220px;height:220px;border-radius:50%;background:#262626;border:2px solid #444;position:relative;touch-action:none}
 #knob{width:80px;height:80px;border-radius:50%;background:#4a8;position:absolute;left:70px;top:70px}
 .btns{display:flex;flex-direction:column;gap:10px}
 button{font-size:18px;padding:12px 18px;border-radius:10px;border:none;background:#333;color:#eee;min-width:110px}
 button.on{background:#4a8;color:#000}
 #horn{background:#a63}
 #horn.on{background:#f94}
 #blocked{color:#f55;font-weight:bold;visibility:hidden}
 small{color:#888}
</style></head><body>
<div id="wrap">
 <div id="vbox"><img id="video" alt="camera"></div>
 <div id="status">
  <span><span id="link" class="dot"></span><span id="linktxt">robot: no reply</span></span>
  <span id="blocked">OBSTACLE</span>
  <span>ahead: <b id="near">-</b></span>
  <span>Wi-Fi: <span id="rssi">-</span></span>
 </div>
 <div id="panel">
  <div id="pad"><div id="knob"></div></div>
  <div class="btns">
   <button id="m1" onclick="setMode(1)">Slow</button>
   <button id="m2" onclick="setMode(2)">Normal</button>
   <button id="m3" onclick="setMode(3)">Fast</button>
  </div>
  <div class="btns"><button id="horn">Horn</button></div>
 </div>
 <small>Drag the green knob, or use the arrow keys / WASD. Space = horn, 1-3 = mode.</small>
</div>
<script>
const video=document.getElementById('video');
video.src='http://'+location.hostname+':81/stream';
video.onerror=()=>setTimeout(()=>{video.src='http://'+location.hostname+':81/stream?'+Date.now()},2000);
const rot=%ROT%;   // VIDEO_ROTATION from the sketch, filled in when the page is sent
document.getElementById('vbox').classList.toggle('side',rot==90||rot==270);
video.style.transform='translate(-50%,-50%) rotate('+rot+'deg)';

let x=0,y=0,mode=0,horn=-1,busy=false,dragging=false;
const keys={};
const pad=document.getElementById('pad'),knob=document.getElementById('knob');

function clamp(v){return Math.max(-100,Math.min(100,Math.round(v)))}
function placeKnob(){knob.style.left=(70+x*0.7)+'px';knob.style.top=(70-y*0.7)+'px'}
function fromPointer(e){
  const r=pad.getBoundingClientRect();
  let dx=(e.clientX-r.left-r.width/2)/(r.width/2-40)*100;
  let dy=-(e.clientY-r.top-r.height/2)/(r.height/2-40)*100;
  const m=Math.hypot(dx,dy); if(m>100){dx*=100/m;dy*=100/m}
  x=clamp(dx);y=clamp(dy);placeKnob();
}
pad.addEventListener('pointerdown',e=>{dragging=true;pad.setPointerCapture(e.pointerId);fromPointer(e)});
pad.addEventListener('pointermove',e=>{if(dragging)fromPointer(e)});
function release(){dragging=false;x=0;y=0;placeKnob();send()}
pad.addEventListener('pointerup',release);
pad.addEventListener('pointercancel',release);

function fromKeys(){
  if(dragging)return;
  let ky=0,kx=0;
  if(keys.ArrowUp||keys.w)ky+=100; if(keys.ArrowDown||keys.s)ky-=100;
  if(keys.ArrowRight||keys.d)kx+=100; if(keys.ArrowLeft||keys.a)kx-=100;
  x=kx;y=ky;placeKnob();
}
document.addEventListener('keydown',e=>{
  if(e.repeat)return;
  if(e.key===' '){hornOn(true);e.preventDefault();return}
  if('123'.includes(e.key)){setMode(+e.key);return}
  keys[e.key.length==1?e.key.toLowerCase():e.key]=true;fromKeys();send();
});
document.addEventListener('keyup',e=>{
  if(e.key===' '){hornOn(false);return}
  keys[e.key.length==1?e.key.toLowerCase():e.key]=false;fromKeys();send();
});

const hb=document.getElementById('horn');
function hornOn(on){horn=on?1:0;hb.classList.toggle('on',on);send()}
hb.addEventListener('pointerdown',e=>{hb.setPointerCapture(e.pointerId);hornOn(true)});
hb.addEventListener('pointerup',()=>hornOn(false));
hb.addEventListener('pointercancel',()=>hornOn(false));

function setMode(m){mode=m;send()}

async function send(){
  if(busy)return; busy=true;
  let q='/cmd?x='+x+'&y='+y;
  if(mode){q+='&m='+mode;mode=0}
  if(horn>=0){q+='&h='+horn;horn=-1}
  try{
    const r=await fetch(q,{cache:'no-store'});
    show(await r.json());
  }catch(e){show(null)}
  busy=false;
}
function show(s){
  const ok=s&&s.link;
  document.getElementById('link').classList.toggle('ok',!!ok);
  document.getElementById('linktxt').textContent=s?(ok?'robot: connected':'robot: no reply'):'camera board: no reply';
  document.getElementById('near').textContent=(ok&&s.near>=0)?s.near+' cm':'-';
  document.getElementById('blocked').style.visibility=(ok&&s.blocked)?'visible':'hidden';
  document.getElementById('rssi').textContent=s?s.rssi+' dBm':'-';
  for(let i=1;i<=3;i++)document.getElementById('m'+i).classList.toggle('on',!!ok&&s.mode==i);
}
// keep sending while the page is open (zeros when idle), so the robot knows the page is there
setInterval(()=>{if(document.visibilityState==='visible')send()},100);
document.addEventListener('visibilitychange',()=>{if(document.visibilityState!=='visible'){x=0;y=0;placeKnob()}});
</script></body></html>)rawliteral";

// ------------------------------------------------------------------ web handlers
static esp_err_t index_handler(httpd_req_t *req) {
  // send the page with VIDEO_ROTATION filled in where it says %ROT%
  httpd_resp_set_type(req, "text/html");
  const char *mark = strstr(PAGE, "%ROT%");
  char num[8];
  snprintf(num, sizeof(num), "%d", VIDEO_ROTATION);
  esp_err_t r = httpd_resp_send_chunk(req, PAGE, mark - PAGE);
  if (r == ESP_OK) r = httpd_resp_send_chunk(req, num, strlen(num));
  if (r == ESP_OK) r = httpd_resp_send_chunk(req, mark + 5, HTTPD_RESP_USE_STRLEN);
  if (r == ESP_OK) r = httpd_resp_send_chunk(req, NULL, 0);
  return r;
}

static bool queryInt(const char *query, const char *key, int &out) {
  char val[12];
  if (httpd_query_key_value(query, key, val, sizeof(val)) != ESP_OK) return false;
  out = atoi(val);
  return true;
}

static esp_err_t cmd_handler(httpd_req_t *req) {
  char query[64] = "";
  if (httpd_req_get_url_query_str(req, query, sizeof(query)) == ESP_OK) {
    int v;
    int x = 0, y = 0;
    if (queryInt(query, "x", v)) x = constrain(v, -100, 100);
    if (queryInt(query, "y", v)) y = constrain(v, -100, 100);
    webX = x;
    webY = y;
    lastWebMs = millis();
    if (queryInt(query, "m", v) && v >= 1 && v <= 3) pendingMode = v;
    if (queryInt(query, "h", v)) pendingHorn = v ? 1 : 0;
  }
  bool link = millis() - lastStatusMs < 1000;
  char json[96];
  snprintf(json, sizeof(json), "{\"link\":%d,\"near\":%d,\"blocked\":%d,\"mode\":%d,\"rssi\":%d}",
           link ? 1 : 0, robotNear, robotBlocked, robotMode, apMode ? 0 : (int)WiFi.RSSI());
  httpd_resp_set_type(req, "application/json");
  httpd_resp_set_hdr(req, "Cache-Control", "no-store");
  return httpd_resp_send(req, json, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t stream_handler(httpd_req_t *req) {
  if (!cameraOk) {
    httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "camera not working");
    return ESP_FAIL;
  }
  Serial.println("Video viewer connected");
  char part[80];
  esp_err_t res = httpd_resp_set_type(req, "multipart/x-mixed-replace;boundary=frame");
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  while (res == ESP_OK) {
    camera_fb_t *fb = esp_camera_fb_get();
    if (!fb) {
      res = ESP_FAIL;
      break;
    }
    size_t n = snprintf(part, sizeof(part),
                        "\r\n--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n", fb->len);
    res = httpd_resp_send_chunk(req, part, n);
    if (res == ESP_OK) res = httpd_resp_send_chunk(req, (const char *)fb->buf, fb->len);
    esp_camera_fb_return(fb);
  }
  Serial.println("Video viewer left");
  return res;
}

static void startServers() {
  httpd_config_t config = HTTPD_DEFAULT_CONFIG();
  config.server_port = 80;
  config.ctrl_port = 32768;
  config.lru_purge_enable = true;
  httpd_uri_t index_uri = {"/", HTTP_GET, index_handler, NULL};
  httpd_uri_t cmd_uri = {"/cmd", HTTP_GET, cmd_handler, NULL};
  if (httpd_start(&pageServer, &config) == ESP_OK) {
    httpd_register_uri_handler(pageServer, &index_uri);
    httpd_register_uri_handler(pageServer, &cmd_uri);
    Serial.println("Web server running on port 80");
  } else {
    Serial.println("Web server failed to start");
  }
  config.server_port = 81;
  config.ctrl_port = 32769;
  httpd_uri_t stream_uri = {"/stream", HTTP_GET, stream_handler, NULL};
  if (httpd_start(&streamServer, &config) == ESP_OK) {
    httpd_register_uri_handler(streamServer, &stream_uri);
    Serial.println("Video server running on port 81");
  } else {
    Serial.println("Video server failed to start");
  }
}

// ------------------------------------------------------------------ camera
static bool startCamera() {
  camera_config_t c = {};
  c.ledc_channel = LEDC_CHANNEL_0;
  c.ledc_timer = LEDC_TIMER_0;
  c.pin_d0 = Y2_GPIO_NUM;  c.pin_d1 = Y3_GPIO_NUM;  c.pin_d2 = Y4_GPIO_NUM;  c.pin_d3 = Y5_GPIO_NUM;
  c.pin_d4 = Y6_GPIO_NUM;  c.pin_d5 = Y7_GPIO_NUM;  c.pin_d6 = Y8_GPIO_NUM;  c.pin_d7 = Y9_GPIO_NUM;
  c.pin_xclk = XCLK_GPIO_NUM;
  c.pin_pclk = PCLK_GPIO_NUM;
  c.pin_vsync = VSYNC_GPIO_NUM;
  c.pin_href = HREF_GPIO_NUM;
  c.pin_sccb_sda = SIOD_GPIO_NUM;
  c.pin_sccb_scl = SIOC_GPIO_NUM;
  c.pin_pwdn = PWDN_GPIO_NUM;
  c.pin_reset = RESET_GPIO_NUM;
  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG;
  c.grab_mode = CAMERA_GRAB_LATEST;      // always the newest picture: less delay while driving
  if (psramFound()) {
    c.frame_size = FRAME_SIZE;
    c.jpeg_quality = JPEG_QUALITY;
    c.fb_count = 2;
    c.fb_location = CAMERA_FB_IN_PSRAM;
  } else {
    Serial.println("No PSRAM - check Tools > PSRAM is set to OPI PSRAM. Using a small picture.");
    c.frame_size = FRAMESIZE_QVGA;
    c.jpeg_quality = 15;
    c.fb_count = 1;
    c.fb_location = CAMERA_FB_IN_DRAM;
  }
  esp_err_t err = esp_camera_init(&c);
  if (err != ESP_OK) {
    Serial.printf("Camera failed to start (error 0x%x) - check the camera ribbon cable\n", err);
    return false;
  }
  sensor_t *s = esp_camera_sensor_get();
  s->set_vflip(s, FLIP_VERTICAL ? 1 : 0);
  s->set_hmirror(s, MIRROR ? 1 : 0);
  return true;
}

// ------------------------------------------------------------------ Wi-Fi
static void startWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.setHostname(HOSTNAME);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.printf("Connecting to %s", WIFI_SSID);
  uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < WIFI_WAIT_MS) {
    delay(250);
    Serial.print(".");
  }
  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    WiFi.setSleep(false);                 // less delay on the controls and video
    Serial.printf("Connected. Open http://%s.local or http://%s\n", HOSTNAME, WiFi.localIP().toString().c_str());
  } else {
    // List what it can hear, to help sort out the name, the antenna or 2.4 GHz problems
    Serial.printf("Could not join \"%s\" (status %d). Networks it can hear:\n", WIFI_SSID, WiFi.status());
    int n = WiFi.scanNetworks();
    if (n <= 0) Serial.println("  none - is the antenna plugged in?");
    for (int i = 0; i < n; i++) {
      Serial.printf("  %-32s %4d dBm  ch %2d%s\n", WiFi.SSID(i).c_str(), WiFi.RSSI(i), WiFi.channel(i),
                    WiFi.SSID(i) == WIFI_SSID ? "   <- yours" : "");
    }
    WiFi.scanDelete();
    // No home Wi-Fi (e.g. driving somewhere else): make its own network instead
    apMode = true;
    WiFi.disconnect(true);
    WiFi.mode(WIFI_AP);
    WiFi.softAP(AP_SSID, AP_PASSWORD);
    Serial.printf("Home Wi-Fi not found. Join the Wi-Fi network \"%s\" and open http://%s\n",
                  AP_SSID, WiFi.softAPIP().toString().c_str());
  }
  if (MDNS.begin(HOSTNAME)) MDNS.addService("http", "tcp", 80);
}

// ------------------------------------------------------------------ robot link
static void sendToRobot(const char *line) {
  Serial1.print(line);
  Serial1.print('\n');
}

static void readRobot() {
  static char buf[48];
  static size_t n = 0;
  while (Serial1.available()) {
    char ch = Serial1.read();
    if (ch == '\r') continue;
    if (ch == '\n') {
      buf[n] = 0;
      int near, blocked, mode;
      if (n > 1 && buf[0] == 'S' && sscanf(buf + 1, "%d %d %d", &near, &blocked, &mode) == 3) {
        bool wasLinked = millis() - lastStatusMs < 1000;
        robotNear = near;
        robotBlocked = blocked;
        robotMode = mode;
        lastStatusMs = millis();
        if (ECHO_TO_USB && !wasLinked) Serial.println("Robot connected");
      }
      n = 0;
    } else if (n < sizeof(buf) - 1) {
      buf[n++] = ch;
    } else {
      n = 0;                              // line too long: drop it
    }
  }
}

// ------------------------------------------------------------------ uploads over Wi-Fi
static void startOTA() {
  ArduinoOTA.setHostname(HOSTNAME);
  ArduinoOTA.setMdnsEnabled(false);       // mDNS is already running (startWiFi)
  if (strlen(OTA_PASSWORD) > 0) {
    ArduinoOTA.setPassword(OTA_PASSWORD);
  } else {
    Serial.println("Note: no OTA_PASSWORD in secrets.h - anyone on your Wi-Fi could upload to this board");
  }
  ArduinoOTA.onStart([]() {
    otaRunning = true;
    sendToRobot("D 0 0");                 // stop the robot before the board goes quiet
    sendToRobot("H 0");
    Serial.println("Wi-Fi upload starting");
  });
  ArduinoOTA.onProgress([](unsigned int done, unsigned int total) {
    static int last = -1;
    int pct = done * 100 / total;
    if (pct / 10 != last) { last = pct / 10; Serial.printf("  %d%%\n", pct); }
    digitalWrite(USER_LED, (millis() / 100) % 2 ? LOW : HIGH);   // fast blink while uploading
  });
  ArduinoOTA.onEnd([]() { Serial.println("Upload done - restarting"); });
  ArduinoOTA.onError([](ota_error_t e) {
    Serial.printf("Wi-Fi upload failed (error %u)\n", e);
    otaRunning = false;
  });
  ArduinoOTA.begin();
  MDNS.enableArduino(3232, strlen(OTA_PASSWORD) > 0);   // shows the board in the IDE's Port menu
}

// ------------------------------------------------------------------ setup / loop
void setup() {
  Serial.begin(115200);
  pinMode(USER_LED, OUTPUT);
  digitalWrite(USER_LED, HIGH);
  delay(1500);                            // time to open the Serial Monitor
  Serial.println("\nsmars_explorer camera board");
  Serial1.begin(115200, SERIAL_8N1, ROBOT_RX, ROBOT_TX);
  cameraOk = startCamera();
  startWiFi();
  startServers();
  startOTA();
  digitalWrite(USER_LED, LOW);            // LED on: ready
}

void loop() {
  static uint32_t lastSend = 0;
  static bool relaying = false;
  static int lastX = 999, lastY = 999;
  static bool wasLinked = false;
  uint32_t now = millis();

  ArduinoOTA.handle();
  if (otaRunning) return;                 // nothing else while an upload is coming in

  readRobot();

  bool pageActive = (now - lastWebMs) < PAGE_TIMEOUT_MS;
  if (pageActive && now - lastSend >= SEND_EVERY_MS) {
    lastSend = now;
    int x = webX, y = webY;
    char line[24];
    snprintf(line, sizeof(line), "D %d %d", x, y);
    sendToRobot(line);
    if (!relaying && ECHO_TO_USB) Serial.println("Page connected");
    relaying = true;
    if (ECHO_TO_USB && (x != lastX || y != lastY)) Serial.println(line);
    lastX = x;
    lastY = y;
  } else if (!pageActive && relaying) {
    sendToRobot("D 0 0");
    sendToRobot("H 0");
    relaying = false;
    lastX = lastY = 999;
    if (ECHO_TO_USB) Serial.println("Page gone - sent stop");
  }

  int m = pendingMode;
  if (m) {
    pendingMode = 0;
    char line[8];
    snprintf(line, sizeof(line), "M %d", m);
    sendToRobot(line);
    if (ECHO_TO_USB) Serial.println(line);
  }
  int h = pendingHorn;
  if (h >= 0) {
    pendingHorn = -1;
    sendToRobot(h ? "H 1" : "H 0");
    if (ECHO_TO_USB) Serial.println(h ? "H 1" : "H 0");
  }

  bool linked = now - lastStatusMs < 1000;
  if (wasLinked && !linked && ECHO_TO_USB) Serial.println("Robot not replying");
  wasLinked = linked;

  // LED: steady when the robot is replying, slow blink when it isn't
  digitalWrite(USER_LED, (linked || (now / 500) % 2) ? LOW : HIGH);
  delay(2);
}
