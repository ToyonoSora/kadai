#カテゴリ変更から画面表示に至るまでのロジックの説明

・カテゴリにはスポーツ、政治、科学の３つがトップダウン形式で表示され、３つの中から選択する

・選択する前はスポーツが選ばれている

・ニュースは各webサイトから取得し多くて15件表示する

・タグとニュースのリンク先が表示される（無料版を使用するとタグが正常に反映されない）


#Webサイトを動作させるために必要な起動手順、必要なインストール作業

1.最初にvisual studio codeを検索エンジンからインストールする

2.visual studio codeのインストールが完了したらvisual studio code内の拡張機能からPythonを検索してインストールする

3.Pythonが導入出来たらLive Serverもインストールする

4.以下の構成に従う

  file name-

    　app.py

    　index.html

    　index.css
    
5.Google AI Studioを検索エンジンから検索してAPIキーをコピーしてapp.py内のAPI_KEY = の""内にAPIキーを貼り付ける

6.visual studio code内のindex.htmlを右クリックしてOpen with Live Serverを選択する
