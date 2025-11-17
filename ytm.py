from ytmusicapi import YTMusic, OAuthCredentials

# Theoretically there's an OAuth option but it seems to be broken atm if the issues page on GitHub is anything to go by. Use this instead: https://ytmusicapi.readthedocs.io/en/stable/setup/browser.html
# In my experience, a private browsing session is ideal, the cookie seems to expire super fast if you don't do that.
ytmusic = YTMusic("browser.json")

# playlist_id = ytmusic.create_playlist(title="test-bot-playlist", description="test playlist for twitch bot")
playlist_id = "PLVeW8QDzf0SWN8k6cMvzytQaBYuX0gnXn"
search_results = ytmusic.search(query="flamingo kero kero bonito", filter="songs")
ytmusic.add_playlist_items(playlist_id, [search_results[0]['videoId']])