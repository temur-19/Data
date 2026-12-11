from telethon import TelegramClient
import pandas as pd
import asyncio

api_id = 39845411
api_hash = "38cb70d70f558bd9d61f53c6056b5288"

client = TelegramClient('session', api_id, api_hash)

async def main():
    channel = '@fudbol'

    data = []

    async for msg in client.iter_messages(channel, limit=10):
        data.append({
            "id": msg.id,
            "text": msg.text or "",
            "date": str(msg.date),
            "views": msg.views or 0
        })

    df = pd.DataFrame(data)
    df.to_csv("posts.csv", index=False, encoding="utf-8")

    print("SAQLANDI! posts.csv tayyor")

with client:
    client.loop.run_until_complete(main())

data = pd.read_csv('posts.csv')
print(data.head)