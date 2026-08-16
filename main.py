from app import build_ui
import sys

def main():
    print("Starting AI Resume Analyzer...")
    demo = build_ui()
    # If running on a local machine, we can open the browser automatically,
    # but Gradio usually prints the URL.
    try:
        demo.launch(server_name="127.0.0.1", server_port=7860, share=False)
    except Exception as e:
        print(f"Error launching app: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
