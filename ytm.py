from ytmusicapi import YTMusic, OAuthCredentials
from py_now_playing import PyNowPlaying, MediaInfo
from functools import reduce
import os.path

class YTMusicWrapper:
    PLAYLIST_FILE_NAME = 'playlistid.txt'
    PLAYLIST_TITLE = "Twitch Bot Queue"
    PLAYLIST_DESCRIPTION = "Playlist to house the queue for the YouTube Music Twitch bot."
    BROWSER_COOKIE_LOCATION = "browser.json"
    APPLICATION_NAME = "LibreWolf"
    YOUTUBE_LINK_PREFIXES = {"watch?v=", "youtu.be/"}
    YOUTUBE_LINK_TERMINATORS = {"?", "&", "/"}
    
    # Theoretically there's an OAuth option but it seems to be broken atm if the issues page on GitHub is anything to go by. Use this instead: https://ytmusicapi.readthedocs.io/en/stable/setup/browser.html
    # In my experience, a private browsing session is ideal, the cookie seems to expire super fast if you don't do that.
    def __init__(self, now_playing: PyNowPlaying):
        self.ytmusic = YTMusic(self.BROWSER_COOKIE_LOCATION)
        self.now_playing = now_playing
        self.current_song = self.__init_now_playing()
        self.now_playing.register_media_properties_changed_callback(self.__on_change_callback)

    # Create a playlist and store the ID in a local text file.
    def __create_playlist(self, playlist_id):
        playlist_id = self.ytmusic.create_playlist(title=self.PLAYLIST_TITLE, description=self.PLAYLIST_DESCRIPTION)
        playlist_file = open(self.PLAYLIST_FILE_NAME, 'w')
        playlist_file.write(playlist_id)
        playlist_file.close()
        print("Playlist created, written to file.")
        
    # Get the ID for the queue playlist from the stored file, or if not exist/invalid, create the playlist.
    def __get_playlist_id(self):
        playlist_id = ''
        if os.path.isfile(self.PLAYLIST_FILE_NAME):
            playlist_file = open(self.PLAYLIST_FILE_NAME, 'r')
            playlist_id = playlist_file.read()
            playlist_file.close()
            print(f"Playlist ID file exists, ID is {playlist_id}")
            try:
                self.ytmusic.get_playlist(playlist_id)
            except:
                print("Invalid playlist ID, creating playlist.")
                self.__create_playlist(playlist_id)
        else:
            print("Playlist ID file does not exist, creating playlist.")
            self.__create_playlist(playlist_id)
        
        return playlist_id
    
    # This gets called whenever the system's currently playing media changes. Except annoyingly, sometimes like three times for no reason.
    def __on_change_callback(self, unused_winrt_session_info, media_info: MediaInfo):
        print("On change callback function called.")
        if media_info != None and media_info.title != None and media_info.title != self.current_song["title"]:
            print(f"Values are as follows: title: {media_info.title}")
            # Remove the current song from the queue.
            playlist_id = self.__get_playlist_id()
            playlist = self.ytmusic.get_playlist(playlistId=playlist_id)
            song_deleted = False
            for track in playlist["tracks"]:
                # Should trigger on the subsequent loop after deletion and we'll be good.
                if song_deleted:
                    # Change the current song.
                    print(f"Changing current song to: {media_info.title}")
                    self.current_song["title"] = media_info.title
                    self.current_song["videoId"] = track["videoId"]
                    break
                # Importantly, since video title (and by extension media_info.title) and song title don't always match, we have to match
                # video ID and not title or we'll miss a lot.
                if track["videoId"] == self.current_song["videoId"]:
                    print(f"Eliminating {track["title"]} by {track["artists"]}")
                    self.ytmusic.remove_playlist_items(playlistId=playlist_id, videos=[track])
                    song_deleted = True
            else:
                print(f"Error removing {self.current_song["title"]} from the queue.")
        else:
            print("Media changed to something not in queue, doing nothing.")

    def __parse_yt_url(self, input_query):
        # Find prefix and remove.
        starting_index = -1
        for prefix in self.YOUTUBE_LINK_PREFIXES:
            index = input_query.find(prefix)
            # Goal is to find the furthest forward point of a prefix such that anything after that is video ID.
            if index != -1 and index > starting_index:
                print(f"Found prefix at {index}, setting to remove at {index + len(prefix)}")
                starting_index = index + len(prefix)
        print(f"Starting index to remove: {starting_index}")
        # Is not a valid YouTube link.
        if starting_index == -1:
            return False
        # Is valid, update string.
        input_query = input_query[starting_index:]
        print(f"New query is {input_query}")
        # Remove query params if they're even there.
        ending_index = -1
        for terminator in self.YOUTUBE_LINK_TERMINATORS:
            ending_index = input_query.find(terminator)
            if ending_index != -1:
                print(f"Ending index to remove: {ending_index}")
                input_query = input_query[0:ending_index]
                print(f"New query is {input_query}")
        print(f"Final video ID: {input_query}")
        return input_query

    # If input is a valid watch ID, add that watch ID to queue. Else, pull the top search result for the query and add that. Assuming song is not already there.
    def add_to_queue(self, input_query):
        playlist_id = self.__get_playlist_id()
        song = None
        video_id = None
        print(f"Input query is\n{input_query}")
        try:
            # Is valid video ID?
            video_id = self.__parse_yt_url(input_query)
            if not video_id:
                raise Exception("Not a URL.")
            # Is valid YT Music ID?
            print(f"Video ID found is {video_id}, checking song validity.")
            song = self.ytmusic.get_song(video_id)
            print(f"Input query is valid URL for song {song["videoDetails"]["title"]}.")
        except:
            print("Invalid as a video ID. Performing search.")
            # No, do search.
            search_results = self.ytmusic.search(query=input_query, filter="songs")
            if len(search_results) == 0:
                return f"⛔ There are no results for your requested song."
            song = self.ytmusic.get_song(search_results[0]['videoId'])
            video_id = search_results[0]['videoId']
            print(f"Search retrieved video ID {search_results[0]['videoId']} to song {song["videoDetails"]["title"]}")
        # Check if song is already in the next 10 songs in the queue. If so, reject request.
        playlist = self.ytmusic.get_playlist(playlistId=playlist_id, limit=10)
        for track in playlist["tracks"]:
            if track["videoId"] == video_id:
                return "This song is already in queue. Try a different request."
        # Add to queue.
        print(f"Adding to queue {song["videoDetails"]["title"]}")
        self.ytmusic.add_playlist_items(playlist_id, [video_id])
        return f"➕ {song["videoDetails"]["title"]} - {song["videoDetails"]["author"]}"

    def __format_queue(self, output_queue):
        output = ""
        counter = 1
        for song in output_queue:
            output = output + f"⌛{counter}: {song} "
            counter = counter + 1
        return output

    def read_queue(self, number_of_songs: int):
        output_queue = list()
        # If invalid input, just go for 10 songs.
        if number_of_songs > 10 or number_of_songs < 1:
            number_of_songs = 10
        counter = number_of_songs
        playlist_id = self.__get_playlist_id()
        past_first_loop = False
        # Arbitrary buffer of 5 just in case there's some lag time on the deletion of songs. Don't think there will be, though.
        playlist = self.ytmusic.get_playlist(playlistId=playlist_id, limit=number_of_songs+5)
        for track in playlist["tracks"]:
            if past_first_loop:
                if counter != 0:
                    # Tracks contain artists data, songs contain author data. In the name of consistency I'm pulling author data. I have no idea which is preferable.
                    output_queue.append(f"{track["title"]} - {self.ytmusic.get_song(track["videoId"])["videoDetails"]["author"]}")
                    counter = counter - 1
                else:
                    return self.__format_queue(output_queue)
            else:
                # Top song is now playing and is thus not in queue.
                past_first_loop = True
        return self.__format_queue(output_queue)
    
    def __init_now_playing(self):
        playlist_id = self.__get_playlist_id()
        playlist=self.ytmusic.get_playlist(playlistId=playlist_id, limit=1)
        return {"title": playlist["tracks"][0]["title"], "videoId": playlist["tracks"][0]["videoId"]}
                
    def get_now_playing(self):
        playlist_id = self.__get_playlist_id()
        playlist = self.ytmusic.get_playlist(playlistId=playlist_id, limit=1)
        return f"🎵 {playlist["tracks"][0]["title"]} - {self.ytmusic.get_song(playlist["tracks"][0]["videoId"])["videoDetails"]["author"]}"
        # If you prefer to use local data, uncomment the following line and use that instead, however artist data is missing because it's usually messed up on now playing.
        # return self.current_song["title"]