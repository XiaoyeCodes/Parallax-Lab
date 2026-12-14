window.parallaxScene = {
  "title": "月下协奏曲",
  "subtitle": "Lunar Serenade",
  "subject": "初音未来",
  "description": "极光下的新东京，初音未来唱响月夜。移动视角，看花瓣、全息音符与远处的城市依次错开。",
  "width": 1080,
  "height": 1920,
  "fps": 60,
  "duration": 8.0,
  "layers": [
    {
      "file": "L1.png",
      "label": "极光夜空",
      "z": 2550.0,
      "src": "media/layer-1.webp",
      "thumb": "media/detail-1.webp",
      "blur_sigma": 0.65
    },
    {
      "file": "L2.png",
      "label": "新东京天际线",
      "z": 1850.0,
      "src": "media/layer-2.webp",
      "thumb": "media/detail-2.webp",
      "blur_sigma": 0.25
    },
    {
      "file": "L3.png",
      "label": "全息音轨",
      "z": 350.0,
      "src": "media/layer-3.webp",
      "thumb": "media/detail-3.webp",
      "motion": {
        "bob_y": 5.0,
        "bob_y_freq": 2.0,
        "rot_deg": 0.45,
        "rot_freq": 1.0,
        "rot_pivot": [
          0.5,
          0.43
        ],
        "alpha_pulse": 0.16,
        "pulse_freq": 2.0
      }
    },
    {
      "file": "L4.png",
      "label": "初音未来",
      "z": 350.0,
      "src": "media/layer-4.webp",
      "thumb": "media/detail-4.webp",
      "motion": {
        "bob_y": 8.5,
        "bob_y_freq": 1.0,
        "rot_deg": 0.55,
        "rot_freq": 1.0,
        "rot_pivot": [
          0.5,
          0.48
        ]
      }
    },
    {
      "file": "L5.png",
      "label": "樱花与音符",
      "z": 620.0,
      "src": "media/layer-5.webp",
      "thumb": "media/detail-5.webp",
      "motion": {
        "bob_x": 8.0,
        "bob_x_freq": 1.0,
        "bob_y": 11.0,
        "bob_y_freq": 1.0,
        "phase": 0.8,
        "alpha_pulse": 0.1,
        "pulse_freq": 2.0
      }
    }
  ],
  "backdrop": "media/backdrop.webp",
  "movie": "media/scene.mp4"
};
