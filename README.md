# 🚦 AI-Based Detection of Two-Wheeler Safety Violations at Toll Plazas

An AI-powered intelligent traffic monitoring system designed to detect two-wheeler safety violations using Deep Learning, Computer Vision, and Optical Character Recognition (OCR). The system aims to improve highway safety, reduce manual monitoring efforts, and support traffic authorities in preventing road accidents.

## 🚀 Features

- 🪖 **Helmet Detection** – Identifies riders travelling with or without helmets.
- 🏍️ **Triple-Riding Detection** – Identifies potential passenger-limit violations.
- 🔢 **Number Plate Detection** – Automatically locates vehicle registration plates.
- 🔍 **OCR Recognition** – Extracts vehicle registration numbers using EasyOCR.
- 🎥 **Real-Time Video Processing** – Processes video footage using OpenCV.
- 📸 **Evidence Capture** – Captures images of suspected traffic violations.
- 📧 **Email Alerts** – Notifies designated authorities about detected violations.
- 📊 **Monitoring Dashboard** – Provides an interface for reviewing violation records.
- 📝 **Violation Logging** – Stores timestamps, violation types, confidence scores, and available vehicle details.

## 🎯 Project Objectives

- Automate the detection of two-wheeler safety violations at toll plazas.
- Reduce dependency on manual traffic monitoring.
- Identify unsafe riding practices using artificial intelligence.
- Contribute to reducing highway accidents and improving road safety.
- Support traffic authorities through organised digital evidence.
- Develop a scalable and intelligent traffic monitoring framework.

## 🛠️ Tech Stack

- 💻 **Programming Language:** Python
- 🧠 **Deep Learning Model:** YOLO26 (Ultralytics)
- 👁️ **Computer Vision:** OpenCV
- 🔤 **Text Recognition:** EasyOCR
- 🔥 **Deep Learning Framework:** PyTorch
- 📊 **Data Processing:** NumPy, Pandas
- 📈 **Data Visualization:** Matplotlib
- 🗃️ **Violation Storage:** CSV
- 📧 **Notification System:** SMTP
- ☁️ **Model Training:** Google Colab
- 🛠️ **Development Environment:** PyCharm / VS Code

## 📊 Model Performance

The trained YOLO26 object detection model achieved the following validation results:

| Evaluation Metric | Performance |
|---|---:|
| Precision | 92.38% |
| Recall | 88.37% |
| mAP@50 | 94.13% |
| mAP@50–95 | 77.47% |
| Model Inference Time | 3.31 ms/frame |

### Object Detection Classes

| Class ID | Class Name |
|---|---|
| 0 | With Helmet |
| 1 | Without Helmet |
| 2 | Rider |
| 3 | Number Plate |

*The reported metrics represent object detection performance. OCR accuracy, triple-riding accuracy, and complete system processing speed require separate evaluation.*

## ⚙️ System Workflow

1. Capture input video from a camera or recorded footage.
2. Process individual video frames using OpenCV.
3. Detect riders, helmet usage, and number plates using YOLO26.
4. Analyse rider counts and identify potential safety violations.
5. Extract registration numbers using EasyOCR.
6. Capture and store violation evidence.
7. Generate violation records and email alerts.
8. Display detected violations for human verification.

## 📁 Project Contents

- `models/` – Trained YOLO26 model weights.
- `dataset/` – Training and validation datasets.
- `videos/` – Input traffic video footage.
- `outputs/` – Processed videos and detection results.
- `evidence/` – Captured violation images.
- `logs/` – Violation records and CSV files.
- `main.py` – Main detection and execution script.
- `data.yaml` – Dataset configuration and class definitions.
- `requirements.txt` – Required Python dependencies.
- `README.md` – Project documentation.

## 🔧 Setup Instructions

### 1. 🔽 Clone this repository

```bash
git clone https://github.com/GauravBorse030/your-repository-name.git
cd your-repository-name
```

### 2. 🐍 Create a virtual environment

```bash
python -m venv env
```

Activate on Windows:

```bash
env\Scripts\activate
```

Activate on Linux/macOS:

```bash
source env/bin/activate
```

### 3. 📦 Install dependencies

```bash
pip install -r requirements.txt
```

### 4. 🧠 Configure the trained model

Place the trained YOLO26 model weights (`best.pt`) inside the `models/` directory and configure the model path in the detection script.

### 5. 🎥 Configure input video

Place the input traffic video inside the `videos/` directory or configure a live camera source.

### 6. ▶️ Run the application

```bash
python main.py
```

### 7. 📊 View detection results

Review the processed video, captured violation evidence, and generated violation records in their respective output directories.

## 🌍 Applications

- Highway toll plazas
- Intelligent Traffic Management Systems (ITMS)
- Smart city surveillance
- Road safety monitoring
- Traffic police assistance
- Automated traffic violation monitoring

## 💡 Impact and Benefits

- Improved highway safety monitoring.
- Reduced manual traffic surveillance workload.
- Faster identification of potential safety violations.
- Digital evidence for traffic authorities.
- Increased awareness of helmet usage and passenger safety.
- Potential contribution towards reducing road accidents and fatalities.

## 📌 Future Enhancements

- 🚔 Integration with RTO and authorised e-Challan systems.
- ☁️ Cloud-based violation monitoring dashboard.
- 📱 Mobile application for traffic authorities.
- 📡 IoT and edge computing integration.
- 🌙 Improved detection under low-light and adverse weather conditions.
- 🎯 Advanced vehicle tracking and rider-to-vehicle association.
- 🔢 Improved number plate recognition accuracy.
- 📈 Traffic violation analytics and accident-risk assessment.
- 📷 Multi-camera monitoring across highway toll plazas.

## ⚠️ Disclaimer

This project is developed for academic, research, and road safety monitoring purposes. Detected violations require human verification before any legal or enforcement action is taken. The system does not independently issue legally enforceable traffic challans.

## 🙏 Acknowledgements

- Department of Computer Science and Engineering (Data Science), R. C. Patel Institute of Technology, Shirpur.
- Project guides and faculty members for their valuable guidance and support.
- Ultralytics, OpenCV, PyTorch, and EasyOCR open-source communities.
- Publicly available datasets and research contributions in intelligent traffic monitoring.

## 📃 License

License information will be specified in the repository's LICENSE file.

## 📞 Contact

For suggestions, collaborations, or contributions, feel free to reach out:

- 👨‍💻 **Developer:** Gaurav Bhojraj Borse
- 📧 **Email:** gauravborse1234567890@gmail.com
- 🔗 **GitHub:** [GauravBorse030](https://github.com/GauravBorse030)

---

⭐ If you find this project useful, consider giving the repository a star!

**Artificial Intelligence for Safer Roads and Smarter Traffic Management.**
