from twitchAPI.twitch import Twitch
from twitchAPI.oauth import UserAuthenticator
from twitchAPI.type import AuthScope, ChatEvent
from twitchAPI.chat import Chat, EventData, ChatMessage, ChatSub, ChatCommand
import asyncio

APP_ID = 'app_id'
APP_SECRET = 'app_secret'
USER_SCOPE = [AuthScope.CHAT_READ, AuthScope.CHAT_EDIT]
TARGET_CHANNEL = 'tkftguillotine'

async def on_ready(ready_event: EventData):
    print('Bot is ready to work, joining channels.')
    await ready_event.chat.join_room(TARGET_CHANNEL)
    # Other init tasks go here.

async def on_message(msg: ChatMessage):
    print(f'in {msg.room.name}, {msg.user.name} said: {msg.text}')

async def run():
    # Authenticate app/user with Twitch. Will require browser flow.
    twitch = await Twitch(APP_ID, APP_SECRET)
    auth = UserAuthenticator(twitch, USER_SCOPE)
    token, refresh_token = await auth.authenticate()
    await twitch.set_user_authentication(token, USER_SCOPE, refresh_token)

    chat = await Chat(twitch)

    # Register callbacks.
    chat.register_event(ChatEvent.READY, on_ready)
    chat.register_event(ChatEvent.MESSAGE, on_message)

    chat.start()

    try:
        input('Presse ENTER to close this application\\n')
    finally:
        chat.stop()
        await twitch.close()

asyncio.run(run())