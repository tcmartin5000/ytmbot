with open(".env", "w", encoding="utf-8") as file:
    win_app_id = input("Input the Windows AUMID for the application (usually a browser) you plan to use YouTube on.\nThe easiest way to find this is to open PowerShell and run Get-StartApps | Select-String \"[application name, not filename]\"\n")
    file.write(f"WINDOWS_APP_ID=\"{win_app_id}\"\n")
    playlist_id = input("If the YouTube playlist you wish to use for your queue already exists, enter the ID here. This is the part of the URL after ?list= but before any & symbols.\nIf the playlist does not yet exist, hit ENTER and one will be created for you when you launch the bot, however this may cause issues on the first run.\n")
    file.write(f"PLAYLIST_ID=\"{playlist_id}\"\n")
    twitch_app_id = input("Create an application at dev.twitch.tv and input the Client ID you recieved here.\n")
    file.write(f"TWITCH_APP_ID=\"{twitch_app_id}\"\n")
    twitch_app_secret = input("Create a new Client Secret for the application you created and input that secret here.\n")
    file.write(f"TWITCH_APP_SECRET=\"{twitch_app_secret}\"\n")
    target_channel = input("Enter the channel name whose chat this bot will reside in as it appears in the channel URL.\n")
    file.write(f"TARGET_CHANNEL=\"{target_channel}\"\n")

print("Environment variables configured. If you would like to manually edit these in the future, open .env in your editor of choice.\nPlease check README.md for other important notes and setup information.")