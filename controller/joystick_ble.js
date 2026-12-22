/**
 * smars_explorer - micro:bit Joystick:bit V2 as a Bluetooth controller.
 *
 * Paste into MakeCode (makecode.microbit.org) -> JavaScript tab.
 * Needs the "bluetooth" extension (Extensions -> bluetooth; accept removing "radio").
 * Project settings (gear icon -> Project Settings): turn on
 *   "No Pairing Required: Anyone can connect via Bluetooth".
 *
 * Sends "x,y,buttons" lines ~20 times a second while connected:
 *   x, y     joystick, 0..1023 (centre ~512)
 *   buttons  bit 0..3 = C, D, E, F   bit 4 = A   bit 5 = B
 * Accepts lines from the robot:
 *   "V"        short vibration
 *   "T<hz>"    short beep, e.g. "T880"
 *   "S<text>"  show text on the LEDs, e.g. "S2"
 */
let connected = false

pins.setPull(DigitalPin.P12, PinPullMode.PullUp)
pins.setPull(DigitalPin.P13, PinPullMode.PullUp)
pins.setPull(DigitalPin.P14, PinPullMode.PullUp)
pins.setPull(DigitalPin.P15, PinPullMode.PullUp)
pins.digitalWritePin(DigitalPin.P16, 0)

bluetooth.startUartService()
basic.showIcon(IconNames.Diamond)          // waiting for the robot

bluetooth.onBluetoothConnected(function () {
    connected = true
    basic.showIcon(IconNames.Yes)
    pins.digitalWritePin(DigitalPin.P16, 1)
    basic.pause(100)
    pins.digitalWritePin(DigitalPin.P16, 0)
})

bluetooth.onBluetoothDisconnected(function () {
    connected = false
    basic.showIcon(IconNames.Diamond)
})

bluetooth.onUartDataReceived(serial.delimiters(Delimiters.NewLine), function () {
    let msg = bluetooth.uartReadUntil(serial.delimiters(Delimiters.NewLine))
    if (msg.length == 0) return
    let cmd = msg.charAt(0)
    if (cmd == "V") {
        pins.digitalWritePin(DigitalPin.P16, 1)
        basic.pause(150)
        pins.digitalWritePin(DigitalPin.P16, 0)
    } else if (cmd == "T") {
        music.playTone(parseInt(msg.substr(1)), 100)
    } else if (cmd == "S") {
        basic.showString(msg.substr(1))
    }
})

basic.forever(function () {
    if (connected) {
        let x = pins.analogReadPin(AnalogPin.P1)
        let y = pins.analogReadPin(AnalogPin.P2)
        let b = 0
        if (pins.digitalReadPin(DigitalPin.P12) == 0) b += 1
        if (pins.digitalReadPin(DigitalPin.P13) == 0) b += 2
        if (pins.digitalReadPin(DigitalPin.P14) == 0) b += 4
        if (pins.digitalReadPin(DigitalPin.P15) == 0) b += 8
        if (input.buttonIsPressed(Button.A)) b += 16
        if (input.buttonIsPressed(Button.B)) b += 32
        bluetooth.uartWriteLine("" + x + "," + y + "," + b)
    }
    basic.pause(50)
})
