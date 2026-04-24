# Virtual Drawing Board 🎨✨

A practical learning project to understand **MediaPipe** and **hand tracking**. This small project demonstrates real-time hand detection and gesture recognition by building an interactive virtual drawing board where you can draw in thin air using hand gestures. Built with **Python**, **OpenCV**, and **MediaPipe Tasks API**.

## ✨ Features
*   **🖐️ Real-time Hand Tracking**: Powered by Google's MediaPipe for highly accurate, low-latency tracking.
*   **🔮 Neon Glow Brushes**: Draw with dynamic neon glow effects, not just standard solid colors.
*   **📐 Smart Shape Recognition**: Draw a rough shape (line, circle, or rectangle), and the AI will snap it into a perfect geometric shape automatically!
*   **⏪ Undo System**: Made a mistake? Hover over the "Undo" button to revert your last stroke.
*   **💾 Export Canvas**: Instantly save your masterpieces to an `exports/` folder with the Save button.
*   **🖌️ Interactive UI Toolbar**: Change colors, tools, and trigger actions by simply "clicking" on-screen buttons with your index finger.
*   **👯 Multi-Hand Support**: Use both hands simultaneously to interact with the UI or draw!
*   **🚀 Modern Stack**: Uses the latest MediaPipe Tasks API, ensuring full compatibility with Python 3.10 to Python 3.14+!

## 🎛️ Feature Access Guide
| Feature | How to Access |
|---------|--------------|
| **Real-time Hand Tracking** | Automatic - just point your hand at the camera |
| **Change Brush Color** | Click color buttons in the top toolbar by pinching your index & thumb |
| **Neon Glow Brushes** | Select brush style from the toolbar buttons |
| **Smart Shape Recognition** | Select "AutoShape" tool → draw rough shape → release pinch to snap to perfect geometry |
| **Undo Last Stroke** | Hover over "Undo" button in toolbar and pinch |
| **Export Canvas** | Click "Save" button in toolbar to export to `exports/` folder |
| **Multi-Hand Support** | Use both hands simultaneously - each can draw or interact with UI independently |

## 🛠️ Installation & Setup
1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/virtual-drawing-board.git
   cd virtual-drawing-board
   ```

2. **Install the dependencies:**
   *(A virtual environment is recommended)*
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the App!**
   ```bash
   python palm.py
   ```
   *(The app will automatically download the lightweight `hand_landmarker.task` AI model on the first run if it's missing).*

## 🎮 How to Use
1. **Hover & Point**: Use your **Index Finger** to point at the screen. A laser pointer will show you exactly where you are aiming.
2. **Click UI Buttons**: To click a button on the top toolbar (like a color or "Undo"), hover over it and **pinch your Index and Thumb together**.
3. **Start Drawing**: Pinch your Index and Thumb together anywhere below the toolbar to start drawing!
4. **AutoShape**: Select the `AutoShape` tool, pinch, and draw a rough circle or rectangle. When you release the pinch, the system will perfectly snap it into shape!

## 📸 Screenshots
*(Add a screenshot of your app here)*

## 🤝 Contributing
Feel free to fork this project, submit pull requests, or send suggestions!

---
*Built with ❤️ using OpenCV and MediaPipe.*
