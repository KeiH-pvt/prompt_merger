from web_app import create_app


def main():
    """AI Agent Prompt Consolidator アプリケーションのエントリーポイント"""
    print("AI Agent Prompt Consolidator を開始中...")
    print("ブラウザで http://localhost:5000 にアクセスしてください")
    
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)


if __name__ == "__main__":
    main()
