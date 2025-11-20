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
    
    # This gets called whenever the system's currently playing media changes.
    def __on_change_callback(self, unused_winrt_session_info, media_info: MediaInfo):
        print("On change callback function called.")
        # For some reason, this callback gets called several times. Shouldn't be an issue so long as we check it's not trying to remove the current song.
        if media_info != None and media_info.title != None and media_info.title != self.current_song:
            print(f"Values are as follows: title: {media_info.title}")
            # Remove the current song from the queue.
            playlist_id = self.__get_playlist_id()
            playlist = self.ytmusic.get_playlist(playlistId=playlist_id)
            for track in playlist["tracks"]:
                # We're going to cross our fingers that there are no duplicate titles. Besides, if there are, we've already run into a bug.
                # Artists do not show up right through Now Playing on YouTube because it pulls channel names and frankly I don't care enough
                # to solve that problem.
                if track["title"] == self.current_song:
                    print(f"Eliminating {track["title"]} by {track["artists"]}")
                    self.ytmusic.remove_playlist_items(playlistId=playlist_id, videos=[track])
                    break
            else:
                print(f"Error removing {self.current_song} from the queue.")
            # Change the current song.
            self.current_song = media_info.title

    def __parse_yt_url(self, input_query):
        # Find prefix and remove.
        starting_index = -1
        for prefix in self.YOUTUBE_LINK_PREFIXES:
            starting_index = input_query.find(prefix)
            if starting_index != -1:
                starting_index = starting_index + len(prefix)
        print(f"Starting index to remove: {starting_index}")
        # Is not a valid YouTube link.
        if starting_index == -1:
            return False
        # Is valid, update string.
        input_query = input_query[starting_index:]
        # Remove query params if they're even there.
        ending_index = -1
        for terminator in self.YOUTUBE_LINK_TERMINATORS:
            ending_index = input_query.find(terminator)
            if ending_index != -1:
                print(f"Ending index to remove: {ending_index}")
                input_query = input_query[0:ending_index]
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
        found_now_playing = False
        # Arbitrary buffer of 5 just in case there's some lag time on the deletion of songs. Don't think there will be, though.
        playlist = self.ytmusic.get_playlist(playlistId=playlist_id, limit=number_of_songs+5)
        for track in playlist["tracks"]:
            if not found_now_playing and (track["title"] != self.current_song):
                continue
            # Now playing track matches the track we've just found.
            elif not found_now_playing and (track["title"] == self.current_song):
                found_now_playing = True
            # Everything subsequent the now playing track is next in queue.
            elif found_now_playing:
                if counter != 0:
                    # Tracks contain artists data, songs contain author data. In the name of consistency I'm pulling author data. I have no idea which is preferable.
                    output_queue.append(f"{track["title"]} - {self.ytmusic.get_song(track["videoId"])["videoDetails"]["author"]}")
                    counter = counter - 1
                else:
                    return self.__format_queue(output_queue)
        return self.__format_queue(output_queue)
    
    def __init_now_playing(self):
        output_queue = list()
        playlist_id = self.__get_playlist_id()
        playlist=self.ytmusic.get_playlist(playlistId=playlist_id, limit=1)
        return playlist["tracks"][0]["title"]
                
    def get_now_playing(self):
        output_queue = list()
        playlist_id = self.__get_playlist_id()
        # Arbitrary buffer of 5 just in case again.
        playlist = self.ytmusic.get_playlist(playlistId=playlist_id, limit=5)
        for track in playlist["tracks"]:
            if track["title"] == self.current_song:
                # Again, using author data for consistency.
                return f"🎵 {track["title"]} - {self.ytmusic.get_song(track["videoId"])["videoDetails"]["author"]}"
        # If you prefer to use local data, uncomment the following line and use that instead, however artist data is missing because it's usually messed up on now playing.
        # return self.current_song