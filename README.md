# Persian License Plate Recognition (ANPR-IR)

![Input](results/picture.jpg)


This project is a **Persian License Plate Recognition system** built with **YOLOv8**.  
The model works in a two-stage pipeline:

1. **PlateModel** → Detects the license plate region in an image or video  
2. **CharModel** → Recognizes the characters (Persian letters and digits) from the cropped plate  

---

## Features
- Detects Persian license plates from both images and videos  
- Separate models for plate detection and character recognition → improved accuracy  
- Plate text normalization and validation (format: 2 digits + 1 letter + 5 digits)  
- Displays recognized plate text on the image using a Persian font  
- **Zoom Preview** for better readability of small plates  
- Optimized video processing by analyzing every Nth frame  

---

## Dataset
The models were trained using the [IR-LPR](https://github.com/mut-deep/IR-LPR) dataset.  
Due to limited resources, only **10% of the dataset** was used for training.

---
## 🔗 Download Models
- [plateModel.pt](https://drive.google.com/file/d/12hiOecmpCwZ0nTEIoF3CqkqrblHDVCFH/view?usp=sharing)
- [charModel.pt](https://drive.google.com/file/d/1HM7_prX1CisUronB0XvDSqUdXFatypp_/view?usp=sharing)


