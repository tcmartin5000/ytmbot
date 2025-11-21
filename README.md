# ytmbot

A hastily cobbled together YouTube music bot for Twitch written in Python. Designed for Windows, to be used in conjunction with a browser or other YouTube player application.

Built using pyTwitchAPI for interfacing with Twitch, ytmusicapi for interfacing with YouTube, and py_now_playing to interface with Windows' media playback information.


# First-Time Setup
## Install dependencies

Before running the application, be sure to install dependencies using
```
pip install -r requirements.txt
```

## Authenticate ytmusicapi

This bot uses the ytmusicapi library, which currently requires browser request headers for authentication. In a private browsing window, log into music.youtube.com. Then, with the devtools window open (press F12), navigate to the Network tab and filter requests by "/browse". Click into any POST request and copy the raw Request Header data (if you don't see any requests, interact with the YouTube Music page while the devtools window is open to generate some).

In a cmd or PowerShell window, run
```
ytmusicapi browser
```
and follow the provided instructions to configure your authentication information. This data should remain valid for a very long time (roughly two years), but if you find it expires quickly, be sure you completed these steps in a private browsing session.

## Generate a Twitch application

Because I am absolutely not going to host this publicly and maintain it, you'll need to generate dev credentials for a Twitch app yourself.

Visit https://dev.twitch.tv/console/apps/create and create an application. For the OAuth URL, use http://localhost:17563. Once the application is created, make note of the Client ID and Client Secret (you will need to manually generate one of these) for later.

## Create a YouTube playlist

While the bot can theoretically create a playlist for you, this causes inconsistencies with reading the currently playing song during the initial session that I simply cannot be bothered to deal with. Visit YouTube Music or YouTube and create a playlist to use as the bot queue, then note the playlist ID. When viewing the playlist page, this will be the part of the URL after ?list= but before any & symbols.

## Find your player/browser's AUMID
This is the most difficult part, frankly. In order to track the currently playing song, I use the WinRT APIs to read local media information. I've opted to use a library called py_now_playing to do this, but the automatic application detection functionality seems to be broken, and rather than rewrite it, I'll ask that you do it yourself.

Open a PowerShell window and run the following command:
```
Get-StartApps | Select-String "[name]"
```
where [name] is replaced with the name of a browser that is **not your primary browser**. This is important, as should you opt to show video or other media on stream that is not a part of your music queue, using the same browser may result in unintended deletions from the queue. Personally, I use Firefox as my default browser, and I've installed LibreWolf as my YouTube playback browser.

Using LibreWolf as an example, running this command will output the following result:
```
@{Name=LibreWolf; AppID={6D809377-6AF0-444B-8957-A3773F02200E}\LibreWolf\librewolf.exe}
@{Name=LibreWolf Private Browsing; AppID=83C1C0F3FA8524B1;PrivateBrowsingAUMID}
@{Name=Uninstall; AppID={6D809377-6AF0-444B-8957-A3773F02200E}\LibreWolf\uninstall.exe}
```
Some applications will come back with one clear AppID and some will not. The correct ID in this case is on the second line, `83C1C0F3FA8524B1`. You may need to trial and error this.

Once again, **I make no guarantees that this works if you use your primary browser, as I did not design it with this in mind.**

## Run the configuration script
Open a cmd or PowerShell in the directory you've downloaded the application and run:
```
python .\configurebot.py
```
Input the requested information and a .env file will be generated containing the requisite data. Should you find that the bot cannot track the current song, you likely got the wrong ID in the previous step, and you may find it easier to directly edit the .env file using Notepad rather than to go through the configuration script again.

# Using the bot
## Set up YouTube
Open your dedicated player browser and log into YouTube. **Do not use YouTube Music,** as it does not refresh between song changes and thus will not recognize songs added to the queue without a manual refresh.

Open your playlist and add at least two songs to start (for reasons outlined under FAQs), then click into the first song on the playlist. You can pause the song at this point, the goal is simply to get Windows to recognize that your browser is now playing media.

## Run the bot
Open a cmd or PowerShell window in the directory where the bot is contained and run the following command to start the bot:
```
python .\bot.py
```
On first run, you will need to give the bot permission to send and receive messages on behalf of an account. This will show up in a browser window. Be sure to authorize the account you wish to use as the bot account.

If all the setup processes went well, you should see that the bot has joined the channel and is ready to perform work. When you're done, pressing ENTER should close the bot.

## Commands
- `!sr [request]` will add a song to the queue, assuming it isn't already there. [request] can be a YouTube or YouTube Music link, or a search query. Songs that are not playable in the YouTube Music app will be deemed invalid, hopefully filtering out chatters who wish to play random hours-long YouTube videos.
- `!song` will list the currently playing song.
- `!queue [number]` will output the songs next in queue. A value of 1 will output only the next song, while a value of 10 will output the next 10 songs. If the value is invalid or larger than 10, the command will output the next 10 songs.

# FAQs
## Why do I need to have songs in queue before I start the bot?
The YouTube interface isn't adding songs to the playlist in real time. It only recognizes that you've added a song when it jumps to the next song and refreshes the page. As such, if you're currently playing the last song in the playlist, I'm pretty sure the next song to play will be an autoplay to another playlist/radio mix. I've not actually tested this, but I'm fairly confident that's what will happen.
## What do I do if the queue runs dry and the player falls off the playlist?
Restart from the top of the playlist. Always start from the top of the playlist or everything will break. Frankly, there's a chance everything will break even if you do this, in which case you'll want to close the bot, start at the top of the playlist, then restart the bot.
## Why am I getting an error saying "invalid argument" or "unauthorized?"
Your browser cookie has expired. Repeat the steps under "Authenticate ytmusicapi."
## Why am I getting [other error]?
Because I cobbled this together hurriedly and didn't thoroughly test it. Everything works fine for me, but I make no guarantees that everything *actually* works fine.
