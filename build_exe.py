"""打包脚本 - 使用 PyInstaller 将应用打包为 Windows exe。

使用方法：
    python build_exe.py
"""

import os
import subprocess
import sys


def find_opencv_data():
    """查找 OpenCV Haar cascade 数据文件路径。"""
    try:
        import cv2
        cv2_path = os.path.dirname(cv2.__file__)
        haar_path = os.path.join(cv2_path, "data")
        if os.path.exists(haar_path):
            return haar_path
    except ImportError:
        pass
    return None


def main():
    """执行打包。"""
    # 基本 PyInstaller 参数
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=HealthReminder",
        "--onefile",
        "--windowed",
        "--noconfirm",
        "--clean",
        # 隐藏导入
        "--hidden-import=pynput.keyboard._win32",
        "--hidden-import=pynput.mouse._win32",
        "--hidden-import=PIL._tkinter_finder",
        "--hidden-import=plyer.platforms.win.notification",
        # 入口点
        "run.py",
    ]

    # 添加 README.md
    readme_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "README.md")
    if os.path.exists(readme_path):
        cmd.append(f"--add-data={readme_path};.")
        print(f"[INFO] README.md 路径: {readme_path}")

    # 添加 OpenCV Haar cascade 数据
    haar_path = find_opencv_data()
    if haar_path:
        cmd.append(f"--add-data={haar_path};cv2/data")
        print(f"[INFO] OpenCV data 路径: {haar_path}")
    else:
        print("[WARNING] 未找到 OpenCV data 路径，人脸检测可能无法使用")

    print("[INFO] 开始打包...")
    print(f"[INFO] 命令: {' '.join(cmd)}")

    result = subprocess.run(cmd, cwd=os.path.dirname(os.path.abspath(__file__)))

    if result.returncode == 0:
        print("\n[SUCCESS] 打包完成！")
        print("[SUCCESS] exe 文件位于: dist/HealthReminder.exe")
    else:
        print(f"\n[ERROR] 打包失败，返回码: {result.returncode}")
        sys.exit(1)


if __name__ == "__main__":
    main()
