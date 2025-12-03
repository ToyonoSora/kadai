# app.py (最終修正版)
import os
import json
import requests
import xml.etree.ElementTree as ET
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS 
from google import genai
from google.genai import types

API_KEY = ""    #ここにAPIキーを記述
try:
    client = genai.Client(api_key=API_KEY)
except Exception as e:
    print(f"Gemini Clientの初期化エラー: {e}")
    client = None

app = Flask(__name__)
CORS(app) 

RSS_FEEDS = {
    'スポーツ': 'https://news.yahoo.co.jp/rss/topics/sports.xml', 
    '政治': 'https://www.nhk.or.jp/rss/news/cat2.xml',     # NHK 政治カテゴリ
    '科学': 'https://news.yahoo.co.jp/rss/topics/science.xml', 
}

# ニュース取得関数
def get_topics(rss_url):
    topics = []
    try:
        res = requests.get(rss_url, timeout=10)
        # Content-Typeが'text/xml'などでない場合もあるため、明示的にエンコーディングを指定
        res.encoding = 'utf-8' 
        root = ET.fromstring(res.text)
        
        # どのRSSフィードでも itemタグを探す
        items = root[0].findall('item') if root.find('channel') is not None else root.findall('.//entry')

        for item in items[:15]: #多くて15件表示
            # item.find('title')や item.find('link')など、適切なタグ名で情報を抽出
            title_element = item.find('title')
            link_element = item.find('link')
            description_element = item.find('description') or item.find('summary')

            title = title_element.text if title_element is not None else 'タイトルなし'
            
            # linkタグの扱いがRSS(URL属性)とAtom(href属性)で異なるため、少し複雑化
            if link_element is not None:
                link = link_element.attrib.get('href') if link_element.attrib.get('href') else link_element.text
            else:
                link = '#'

            description = description_element.text if description_element is not None else ''

            topics.append({
                'title': title,
                'link': link,
                'description': description,
            })
    except Exception as e:
        print(f"RSS取得エラー ({rss_url}): {e}")
    return topics

# Gemini APIによるタグ付け関数
def tag_topic(content):
    if client is None:
        return ["APIクライアント未初期化"]
        
    system_prompt = """
        # 命令
        入力されるニュース記事の文章に関連するタグを、日本語の単語で最大3つ、出力形式に合わせて出力する。
        # 制約条件
        出力にデータ以外の情報は含めない。
        # 出力形式
        ["タグ1", "タグ2"]
    """
    request_prompt = {
        'context': system_prompt,
        'maxOutputTokens': 100,
        'messages': [{'author': 'user', 'content': content}],
        'temperature': 0.1,
        'topP': 1.0,
    }

    try:
        # 🚨 必須の修正点: 安全性設定を緩和する
        config = types.GenerateContentConfig(
            system_instruction=request_prompt['context'],
            max_output_tokens=request_prompt['maxOutputTokens'],
            temperature=request_prompt['temperature'],
            top_p=request_prompt['topP'],
            
            safety_settings=[
                types.SafetySetting(
                    category=types.HarmCategory.HARM_CATEGORY_HARASSMENT,
                    threshold=types.HarmBlockThreshold.BLOCK_NONE),
                types.SafetySetting(
                    category=types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
                    threshold=types.HarmBlockThreshold.BLOCK_NONE),
                types.SafetySetting(
                    category=types.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
                    threshold=types.HarmBlockThreshold.BLOCK_NONE),
                types.SafetySetting(
                    category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
                    threshold=types.HarmBlockThreshold.BLOCK_NONE),
            ]
        )
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=request_prompt['messages'][0]['content'],
            config=config, # 💡 config が適用されているか確認
        )
        
        # 修正 1: response.text が None でないか確認する
        if response.text is None:
            #print("!!! WARNING !!! Gemini API応答にテキストなし。コンテンツブロックの可能性。")
            return ["コンテンツブロック"] 
            
        res_str = response.text.strip()
        
        # 修正 2: JSON解析
        if res_str.startswith('[') and res_str.endswith(']'):
            return json.loads(res_str)
        else:
             #print(f"!!! WARNING !!! Gemini APIが期待されるJSON形式を返しませんでした: {res_str[:50]}...")
             return [res_str[:20] + "..."] 
             
    except Exception as e:
        #print(f"!!! API ERROR !!! 種類: {type(e).__name__}, 詳細: {e}")
        return ["APIエラー"]

# --- Flask エンドポイント ---
@app.route('/')
def serve_index():
    return send_from_directory(os.path.dirname(os.path.abspath(__file__)), 'index.html')

@app.route('/get_news', methods=['GET'])
def get_news():
    category = request.args.get('category', 'スポーツ') 
    rss_url = RSS_FEEDS.get(category)

    if not rss_url:
        return jsonify({"error": "無効なカテゴリです"}), 400

    # 1. RSSからニュースを取得
    topics = get_topics(rss_url)
    
    if not topics:
        # RSS取得エラーの詳細をクライアントに返す
        return jsonify({"error": f"ニュースの取得に失敗しました。カテゴリ: {category}"}), 500

    # 2. ニュースごとにGemini APIでタグ付け
    all_tagged_topics = []
    for topic in topics:
        # contentを短くしすぎないように注意 (最大1000文字程度まで)
        content = topic['title'] + ' ' + topic['description']
        topic['tags'] = tag_topic(content)
        all_tagged_topics.append(topic)
        
    return jsonify(all_tagged_topics)

@app.route('/<path:filename>')
def serve_static(filename):
    return send_from_directory(os.path.dirname(os.path.abspath(__file__)), filename)

if __name__ == '__main__':
    app.run(debug=True)