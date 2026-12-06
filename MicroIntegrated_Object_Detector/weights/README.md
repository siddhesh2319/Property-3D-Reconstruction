# Model weights

This folder intentionally does not include a third-party pretrained checkpoint or
company-trained weights. Place the approved model checkpoint here, for example:

- `best.pt` — company-specific model after fine-tuning

Then edit the user's application config so `model_path` is `weights/best.pt`.
For an initial demonstration, the default `yolov8n.pt` checkpoint is resolved by
Ultralytics and may be downloaded on first run. Inference itself is performed
locally. For fully offline deployment, copy the model checkpoint into this folder
before packaging the application.
