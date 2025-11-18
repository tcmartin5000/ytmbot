from ytmusicapi import YTMusic, OAuthCredentials
from winmedia import NowPlayingWrapper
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
    def __init__(self):
        self.ytmusic = YTMusic(self.BROWSER_COOKIE_LOCATION)
        self.now_playing = NowPlayingWrapper(self.APPLICATION_NAME)
        self.current_song = self.now_playing.get_now_playing_info()
        self.now_playing.set_on_change_callback(self.__on_change_callback)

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
            print("Playlist ID file exists, ID is " + playlist_id)
            try:
                self.ytmusic.get_playlist(playlist_id)
            except:
                print("Invalid playlist ID, creating playlist.")
                self.__create_playlist(playlist_id)
        else:
            print("Playlist ID file does not exist, creating playlist.")
            self.__create_playlist(playlist_id)
        
        return playlist_id
    
    # Passed to the NowPlayingWrapper, this gets called whenever the system's currently playing media changes. May need to type this param but it doesn't like that rn for some reason so we'll try not to first.
    def __on_change_callback(self, media_info):
        if media_info != None and media_info.title != None and media_info.artist != None:
            # Remove the current song from the queue.
            playlist_id = self.__get_playlist_id()
            playlist = self.ytmusic.get_playlist(playlistId=playlist_id)
            for track in playlist["tracks"]:
                # We're going to cross our fingers that there are no duplicate titles. Besides, if there are, we've already run into a bug.
                # Artists do not show up right through Now Playing on YouTube because it pulls channel names and frankly I don't care enough
                # to solve that problem.
                if track["title"] == self.current_song["title"]:
                    self.ytmusic.remove_playlist_items(track["videoId"])
                    break
            else:
                print("Error removing " + self.current_song["title"] + " - " + self.current_song["author"] + " from the queue.")
            # Change the current song.
            self.current_song["title"] = media_info.title
            self.current_song["author"] = media_info.artist

    def __parse_yt_url(self, input_query):
        # Find prefix and remove.
        starting_index = -1
        for prefix in self.YOUTUBE_LINK_PREFIXES:
            starting_index = input_query.find(prefix)
            if starting_index != -1:
                starting_index = starting_index + len(prefix)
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
                input_query = input_query[0:ending_index]
        return input_query

    # If input is a valid watch ID, add that watch ID to queue. Else, pull the top search result for the query and add that. Assuming song is not already there.
    def add_to_queue(self, input_query):
        playlist_id = self.__get_playlist_id()
        song = None
        video_id = None
        try:
            # Is valid video ID?
            if not self.__parse_yt_url(input_query):
                raise Exception("Not a URL.")
            # Is valid YT Music ID?
            song = self.ytmusic.get_song(video_id)
        except:
            # No, do search.
            search_results = self.ytmusic.search(query=input_query, filter="songs")
            song = self.ytmusic.get_song(search_results[0]['videoId'])
            video_id = search_results[0]['videoId']
        # Check if song is already in the next 10 songs in the queue. If so, reject request.
        playlist = self.ytmusic.get_playlist(playlistId=playlist_id, limit=10)
        for track in playlist["tracks"]:
            if track["videoId"] == video_id:
                return "This song is already in queue. Try a different request."
        # Add to queue.
        self.ytmusic.add_playlist_items(playlist_id, input_query)
        return "➕ " + song["videoDetails"]["title"] + " - " + song["videoDetails"]["author"]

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
            if not found_now_playing and (track["title"] != self.current_song["title"] or track["author"] != self.current_song["author"]):
                continue
            # Now playing track matches the track we've just found.
            elif not found_now_playing and (track["title"] == self.current_song["title"] and track["author"] == self.current_song["author"]):
                found_now_playing = True
            # Everything subsequent the now playing track is next in queue.
            elif found_now_playing:
                if counter != 0:
                    output_queue.append("⌛" + str(counter - number_of_songs + 1) + ": " + track["title"] + " - " + track["author"] + ", ")
                    counter = counter - 1
                else:
                    return output_queue
                
    def get_now_playing(self):
        return self.current_song["title"] + " - " + self.current_song["author"]