from py_now_playing import PyNowPlaying, PlaybackInfo, MediaInfo

class NowPlayingWrapper:
    def __init__(self, application_name):
        self.pnp = None
        self.application_name = application_name
    async def async_init(self):
        apps = await PyNowPlaying.get_active_app_user_model_ids()
        for app in apps:
            if app["Name"] == self.application_name:
                self.pnp = await PyNowPlaying.create(aumid=app["AppID"])
                break
        else:
            raise Exception("Application not currently playing media.\nCurrent applications playing media include:\n" + str(apps))
    # Some nonsense to handle an async constructor.
    def __await__(self):
        return self.async_init().__await__()
    
    def set_on_change_callback(self, callback_function):
        self.pnp.register_media_properties_changed_callback(callback_function)

    def get_now_playing_info(self):
        # Match to the format that the ytm library is using for consistency.
        song_info = {"title": "", "artist": ""}
        now_playing_song_info = self.pnp.get_media_info()
        song_info["title"] = now_playing_song_info.title
        song_info["author"] = now_playing_song_info.artist
        return song_info