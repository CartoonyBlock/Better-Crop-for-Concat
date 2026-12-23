\[!NOTE]

Better-Crop is an unofficial community companion app built for Concat. Instead of dragging sliders and guessing percentages in Concat's Crop panel, you can frame your video visually by hand and copy exact Left, Top, Right, and Bottom values in seconds.



About



Better-Crop gives you an interactive 8-handle crop box over your video frame. Drag the edges or corners, snap to social aspect ratios, trim out black letterboxing bars automatically, and copy the exact 1-decimal percentages straight into Concat.

Everything runs 100% locally on your machine using Python's built-in standard library—no pip install, no external packages, and no background terminal clutter.

Good for: Framing screen recordings, cropping gameplay or chess boards, vertical Shorts/Reels/TikTok reframing, and pixel-exact cuts.



Highlights



• Zero dependencies. Runs out of the box without a need for pip install.

• 100% local \& offline. Your frames never leave your computer.

• Visual 8-handle dragging. Resize any corner, edge, or drag the entire crop box freely.

• Auto-loads saved-frames/. Automatically opens the newest frame you save from Concat on launch (or with one click via Load Latest Saved).

• Trim Black Bars. One-click edge detection strips letterboxing/pillarboxing so percentages match your actual clip bounds.

• Solid Mask Preview (Mask: Solid). Toggle between dimmed overlay and solid black edges to match Concat's hard cut preview.

• Aspect Ratio Presets. Instant 16:9, 9:16, 1:1, and 4:5 framing.

• 1-Pixel Keyboard Nudging. Use Arrow keys (Shift + Arrow for 10px) for exact alignment.

• 1-Click Copy. Individual Copy buttons next to Left, Top, Right, and Bottom rounded to Concat's 0.1% precision.



Quick Start



1\. Make sure Python 3 is installed on your machine.

2\. Download or clone this repository.

3\. Double-click Better-Crop.bat (Windows) or run python app.py in your terminal.

4\. (Optional) Right-click Better-Crop.bat -> Send to -> Desktop to create a desktop shortcut.



How to Use with Concat



1\. In Concat's preview player, right-click your video and choose Save Video Frame As..., saving it inside the saved-frames/ folder (or take a screenshot and load it inside Better-Crop).

2\. Launch Better-Crop (or click Load Latest Saved).

3\. If your saved frame has black bars around the video, click Trim Black Bars.

4\. Drag the handles to frame your shot, then click Copy next to Left, Top, Right, and Bottom to paste them into Concat's Crop menu.



Repository Layout



• Better-Crop.bat — Windowless Windows launcher (pythonw -B app.py).

• app.py — Lightweight local host and standalone desktop app-window launcher.

• index.html — Interactive crop canvas UI and percentage math.

• saved-frames/ — Drop or save your Concat video frames here for automatic loading.

• connector.py — Experimental JSON-RPC bridge for Concat's local automation API.

