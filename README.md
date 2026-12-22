# Watchr AI — Enterprise Video Surveillance Platform

![Watchr Demo](results/demo.gif)

Watchr AI is a production-grade, multi-camera computer vision and AI surveillance engine designed for B2B retail and enterprise security. Running highly optimized Ultralytics YOLOv8 models on edge hardware (CUDA/TensorRT/ONNX), it achieves **sub-100ms** inference latency while concurrently tracking hundreds of individuals across multiple camera feeds.

---

## ⚡ Features

- **BoT-SORT Multi-Camera Tracking**: Persistent identification and re-identification (ReID) across multiple IP cameras and webcam streams using state-of-the-art BoT-SORT object tracking.
- **Sub-100ms Inference (Edge Optimized)**: Benchmarked inference times as low as 9ms per frame via highly-optimized TensorRT and ONNX execution providers.
- **Theft & Shoplifting Detection**: Heuristic behavioral analysis mapping bounding boxes to store 'shelves' and 'billing' zones to detect suspicious dwell times and confidence-drop signatures indicating theft.
- **Early-Warning Fire & Smoke ML**: Specialized secondary ML pipeline to identify thermal and visual anomalies prior to full-scale fire.
- **Full Stack React + Flask Platform**: Beautiful Next.js/Vite React dashboard backed by a secure Python Flask backend and Supabase for persistent telemetry.

---

## 🖼️ Detection Results

### Standard Tracking & Zone Mapping
![Tracking](results/sample_1.jpg)

### BoT-SORT Re-Identification
![ReID](results/sample_2.jpg)

### Suspect Detection & Lockdown
![Theft Detection](results/sample_3.jpg)

---

## 🏗️ System Architecture

```mermaid
graph TD;
    Camera1["IP Camera 1"] --> Engine;
    Camera2["IP Camera 2"] --> Engine;
    Camera3["Webcam"] --> Engine;
    
    subgraph Edge Node
    Engine["Watchr C++ / Python Engine\n(YOLOv8 + BoT-SORT)"]
    FireML["Fire/Smoke Detector"]
    Tracking["Zone Map & Heuristics"]
    end
    
    Engine -.-> FireML;
    Engine -.-> Tracking;
    Tracking --> Backend;
    FireML --> Backend;
    
    subgraph Server Infrastructure
    Backend["Flask Secure REST API"]
    DB[("Supabase PostgreSQL")]
    end
    
    Backend --> DB;
    Backend --> Dashboard;
    
    subgraph Client Application
    Dashboard["Next.js + Tailwind Dashboard"]
    SecurityStaff(("Security Staff"))
    end
    
    Dashboard --> SecurityStaff;
```

---

## 🚀 Setup & Launch

Running Watchr is designed to be frictionless for enterprise deployments.

### 1. Start the Platform
The backend API and frontend dashboard have been fully dockerized for deployment ease.
```bash
docker-compose up -d --build
```
*Your dashboard will now be live at `http://localhost:8080`, talking to the backend at `http://localhost:5050`.*

### 2. Run the AI Edge Engine
Because the core AI relies heavily on direct GPU acceleration, CUDA compilation, PyAudio, and OpenCV window management, the edge engine should be run natively on the host:
```bash
# On Windows
start_watchr.bat

# Or manually:
cd ai-engine
python main.py
```

---

## 📊 Proof of Claims: Run the Benchmark
We provide a standalone benchmark suite to validate our edge-latency claims locally.
```bash
python benchmark.py
```
**Example Output:**
```
--------------------------------------------------
 BENCHMARK RESULTS
--------------------------------------------------
 Total Frames: 100
 Image Size:   (480, 640, 3)
 Avg Latency:  17.20 ms
 P95 Latency:  24.10 ms
 Target:       sub-100ms -> [PASSED]
```

---

<p align="center">
  <i>Built for high-stakes retail environments.</i>
</p>
