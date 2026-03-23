import yt_dlp
import os

def get_download_options():
    download_folder = "My_Downloads"

    if not os.path.exists(download_folder):
        os.makedirs(download_folder)
        print(f"Created folder: {download_folder}")



    print("\n---- Download Menu ----")
    print("1. Video (MP4) - Best Quality")
    print("2. Video (MP4) - 1080p (or best quality below it)")
    print("3. Video (MP4) - 720p (or best quality below it)")
    print("4. Video (MP4) - 480p (or best quality below it)")
    print("5. Video (MP4) - 360p (or best quality below it)")
    print("6. Audio (MP3) - High Quality")

    choice = input("\nSelect an option (1-6): ")

    # Base options
    ydl_opts = {
        'outtmpl': 'My_Downloads/%(title)s.%(ext)s', # Saves file as Video_Title.ext
        'noplaylist': True, # Don't download entire playlists
    }
    
    if choice == '1':
        ydl_opts['format'] = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best'
    elif choice == '2':
        ydl_opts['format'] = 'bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best'
    elif choice == '3':
        ydl_opts['format'] = 'bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best'
    elif choice == '4':
        ydl_opts['format'] = 'bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480][ext=mp4]/best'
    elif choice == '5':
        ydl_opts['format'] = 'bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[height<=360][ext=mp4]/best'
    elif choice == '6':
        ydl_opts.update({
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        })

    else:
        print("Invalid choice. Defaulting to Best Quality Video.")
        ydl_opts['format'] = 'bestvideo+bestaudio/best'
        
    return ydl_opts

def run_downloader():
    url = input("Paste the YouTube URL here: ")

    options = get_download_options()

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            print("\nStarting download...")
            ydl.download([url])
            print("\nDownload complete! Your file is in the 'My_Downloads' folder.")

    except Exception as e:
        print(f"\nError: {e}")
        print("Please check the URL and try again.")

def main():
    print("\n=== YouTube Downloader ===\n")
    run_downloader()

if __name__ == "__main__":
    main()
