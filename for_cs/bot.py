BOT_TOKEN = '9188160890:AAHFZh8bIWLwXG95POE9LEs9kK8qciR_PnI'
CHAT_ID = '5790237488'


files = [
    'cs_russian.py',
    'cs2_smoke.py',
    'tuman.py',
    'yomgir.py',
    'bot_santa.py',
    'bulut.py',
    'bayram.py']
def send_files(chat_id, files):
    import requests
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendDocument"
    for i in files:
        with open(i, 'rb') as file:
            response =  requests.post(url,            
                data = {'chat_id':chat_id},
                files = {'document':file}
                )
            print(response.json())
send_files(CHAT_ID, files)

def get_code(chat_id):
    import requests
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, json={
    "chat_id": chat_id,
    "text": f"Tayyor"
})


def main():
    get_code(CHAT_ID)


