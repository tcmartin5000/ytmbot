from twitchAPI.twitch import Twitch
from twitchAPI.oauth import UserAuthenticator
from twitchAPI.type import AuthScope, ChatEvent
from twitchAPI.chat import Chat, EventData, ChatMessage, ChatSub, ChatCommand
from py_now_playing import PyNowPlaying
from ytm import YTMusicWrapper
import asyncio

APP_ID = 'app_id'
APP_SECRET = 'app_secret'
USER_SCOPE = [AuthScope.CHAT_READ, AuthScope.CHAT_EDIT]
TARGET_CHANNEL = 'tkftguillotine'
APPLICATION_NAME = "LibreWolf"
ytm_instance = None

async def on_ready(ready_event: EventData):
    await ready_event.chat.join_room(TARGET_CHANNEL)
    # This is way easier to await here than anywhere else even if it's not really logical to have it organized here. Oh well.
    now_playing = None
    apps = await PyNowPlaying.get_active_app_user_model_ids()
    print(apps)
    for app in apps:
        if app["Name"] == APPLICATION_NAME:
            now_playing = await PyNowPlaying.create(aumid=app["AppID"])
            break
        else:
            raise Exception("Application not currently playing media.\nCurrent applications playing media include:\n" + str(apps))
    ytm_instance = YTMusicWrapper(now_playing)
    print('Bot is ready to work, channel joined.')


async def on_message(msg: ChatMessage):
    if msg.text[0:4] == "!sr ":
        ytm_instance.add_to_queue(msg.text[4:])
        print(f'{msg.user.name} requested song: {msg.text[4:]}')

    if msg.text[0:7] == "!queue ":
        ytm_instance.read_queue(int(msg.text[7:]))
        print(f'{msg.user.name} requested queue.')

    if msg.text[0:6] == "!song":
        ytm_instance.get_now_playing()
        print(f'{msg.user.name} requested current song.')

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
        input('Presse ENTER to close this application\n')
    finally:
        chat.stop()
        await twitch.close()

asyncio.run(run())