#!/usr/bin/env bash
#
# v2 is because this script changes wallpapers randomly but do not apply the same wallpaper twice
# until all the wallpapers has cycled ones then only it will consider used wallpapers again

# source directory for images
image_directory="$HOME/Pictures/wallpapers/"
[ ! -d "$image_directory" ] && image_directory="$HOME/Downloads/wallpapers/"

# check which wallpaper daemon is available
if command -v awww >/dev/null 2>&1; then
  if ! pgrep -x "awww-daemon" >/dev/null; then
    nohup awww-daemon --no-cache &
    echo $(ls "$image_directory" 2>/dev/null | wc -l) | cat >/tmp/awww_number_of_img
  fi
elif command -v swww >/dev/null 2>&1; then
  if ! pgrep -x "swww-daemon" >/dev/null; then
    swww-daemon &
  fi
fi

# creating a temporary file with absolute wallpaper files path
absolute_path() {
  output_file="/tmp/awww_unused_files"
  find "$image_directory" -type f -exec readlink -f {} \; >"$output_file"
  # echo "unused files output file updated"
}

# update with new file paths , whenever you make changes in the main directory of images (like bring new images or delete exisiting one)
no_of_img=$(ls "$image_directory" 2>/dev/null | wc -l)
if [ ! -f /tmp/awww_number_of_img ] || [ "$(cat /tmp/awww_number_of_img 2>/dev/null)" != "$no_of_img" ]; then
  # echo "updating index .........."
  echo "$no_of_img" >/tmp/awww_number_of_img
  absolute_path
fi

# update / generate new paths only if either file is missing or file is empty
unused_file_path="/tmp/awww_unused_files"
if [ ! -s "$unused_file_path" ] || [ ! -e "$unused_file_path" ]; then
  # echo "absolute path executed........"
  absolute_path

fi

# choose a random file from the temporary indexed files
random_line=$(shuf -n 1 "$unused_file_path")
# update the wallpaper with that newly chosen random file
if command -v awww >/dev/null 2>&1; then
  awww img "$random_line" --transition-type grow --transition-angle 90 --transition-pos top --transition-step 4 --transition-fps 255 --transition-bezier .2,1.7,0.4,1
elif command -v swww >/dev/null 2>&1; then
  swww img "$random_line" --transition-type grow --transition-angle 90 --transition-pos top --transition-step 4 --transition-fps 255 --transition-bezier .2,1.7,0.4,1
elif command -v swaybg >/dev/null 2>&1; then
  killall swaybg 2>/dev/null
  nohup swaybg -i "$random_line" -m fill >/dev/null 2>&1 &
fi
# delete the line(file) from the temporary indexed file to make sure it will never get chosen at random (it will be available again once it done iterating over each file)
escaped_line=$(printf "%s\n" "$random_line" | sed 's/[\/&]/\\&/g')
sed -i "/$escaped_line/d" "$unused_file_path"
# echo "removed : $random_line"

echo "done"
