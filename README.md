# Vanish Cam

A webcam filter: press your palms together at your chest and you dissolve into a flock of crows, leaving the empty room behind. Do it again to come back. The result can be used as a camera in Teams, Zoom or any other app.

Everything runs on your own machine. No video is sent anywhere.

## How it works

1. **Empty-room photo.** You step out of view and the page saves a frame of the room without you.
2. **Person mask.** MediaPipe's selfie segmenter marks which pixels are you.
3. **Gesture.** MediaPipe's hand landmarker watches for two palms pressed together.
4. **Vanish.** Your pixels are replaced by the saved room photo while crows fly out.
5. **Virtual camera.** The page sends each finished frame to `server.py`, which uses GStreamer to write it into a `v4l2loopback` device called "Vanish Cam".

## Requirements (Linux)

- Python 3 (standard library only)
- A Chromium-based browser
- For the virtual camera: the `v4l2loopback` kernel module and GStreamer (`gst-launch-1.0` with the "good" plugins)

Without `v4l2loopback` the page still works as a preview.

## Run

```
./start.sh
```

This loads the virtual camera driver if needed (asks for your sudo password), starts the server and opens http://127.0.0.1:8765/.

To load the driver by hand:

```
sudo modprobe v4l2loopback video_nr=10 card_label="Vanish Cam" exclusive_caps=1
```

## Use

1. Allow camera access, then step out of view until the status says "Ready".
2. Step back in. Press your palms together at your chest and hold for about half a second.
3. In Teams or Zoom, choose **Vanish Cam** as the camera. Keep the demo tab open during the call.

Keys: **Space** vanish / reappear, **B** recapture the empty room, **C** show only the picture.

Add `?delegate=GPU` to the URL to run the models on the GPU instead of the CPU.

## Known limits

- The camera and the lighting must not change after the empty room is captured.
- Pressed palms are sometimes seen as a single hand; use Space if the gesture does not trigger.
- The demo tab holds the real webcam, so other apps must use "Vanish Cam", not the real device.

## Third-party files

`vendor/` contains `@mediapipe/tasks-vision` and `models/` contains the MediaPipe hand landmarker and selfie segmenter models, all from Google under the Apache License 2.0 (see `vendor/LICENSE-mediapipe`).
