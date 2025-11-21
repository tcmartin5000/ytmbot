from twitchAPI.twitch import Twitch
from twitchAPI.oauth import UserAuthenticator
from twitchAPI.type import AuthScope, ChatEvent
from twitchAPI.chat import Chat, EventData, ChatMessage, ChatSub, ChatCommand
from py_now_playing import PyNowPlaying
from ytm import YTMusicWrapper
from dotenv import load_dotenv
import os
import asyncio

load_dotenv()
APP_ID = os.getenv("TWITCH_APP_ID")
APP_SECRET = os.getenv("TWITCH_APP_SECRET")
USER_SCOPE = [AuthScope.CHAT_READ, AuthScope.CHAT_EDIT]
TARGET_CHANNEL = os.getenv("TARGET_CHANNEL")
WINDOWS_APP_ID = os.getenv("WINDOWS_APP_ID")
PLAYLIST_ID = os.getenv("PLAYLIST_ID")
ytm_instance = None

async def on_ready(ready_event: EventData):
    await ready_event.chat.join_room(TARGET_CHANNEL)
    # This is way easier to await here than anywhere else even if it's not really logical to have it organized here. Oh well.
    now_playing = None
    try:
        now_playing = await PyNowPlaying.create(aumid=WINDOWS_APP_ID)
    except:
        print("Application ID is invalid, please try a different ID.")
        exit()
    global ytm_instance
    ytm_instance = YTMusicWrapper(now_playing, PLAYLIST_ID)
    print('Bot is ready to work, channel joined.')

async def on_song_request(cmd: ChatCommand):
    await cmd.reply(ytm_instance.add_to_queue(cmd.parameter))

async def on_queue_request(cmd: ChatCommand):
    try:
        await cmd.reply(ytm_instance.read_queue(int(cmd.parameter)))
    except:
        await cmd.reply(ytm_instance.read_queue(10))

async def on_now_playing_request(cmd: ChatCommand):
    await cmd.reply(ytm_instance.get_now_playing())

async def run():
    # Authenticate app/user with Twitch. Will require browser flow.
    twitch = await Twitch(APP_ID, APP_SECRET)
    auth = UserAuthenticator(twitch, USER_SCOPE)
    token, refresh_token = await auth.authenticate()
    await twitch.set_user_authentication(token, USER_SCOPE, refresh_token)

    chat = await Chat(twitch)

    # Register callbacks.
    chat.register_event(ChatEvent.READY, on_ready)
    chat.register_command('sr', on_song_request)
    chat.register_command('queue', on_queue_request)
    chat.register_command('song', on_now_playing_request)

    chat.start()

    try:
        input('Presse ENTER to close this application\n')
    finally:
        chat.stop()
        await twitch.close()

asyncio.run(run())