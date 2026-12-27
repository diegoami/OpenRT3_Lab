cd /home/user/walk; F=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf; rm -rf cut3; mkdir -p cut3; : > cut3/list.txt; i=0
enc="-c:v libx264 -crf 21 -r 24 -pix_fmt yuv420p"
card(){ i=$((i+1)); o=$(printf %02d $i); printf '%s' "$2" > cut3/$o.txt; ffmpeg -nostdin -y -loglevel error -f lavfi -i color=c=0x1d1a16:s=1280x984:d=$1:r=24 -vf "drawtext=fontfile=$F:textfile=cut3/$o.txt:x=(w-tw)/2:y=(h-th)/2:fontsize=32:line_spacing=16:fontcolor=0xf0e6d0" $enc cut3/$o.mp4; echo "file '$o.mp4'" >> cut3/list.txt; }
scene(){ i=$((i+1)); o=$(printf %02d $i); printf '%s' "$3" > cut3/$o.txt; ffmpeg -nostdin -y -loglevel error -framerate $2 -i bf/$1-%03d.jpg -vf "drawtext=fontfile=$F:textfile=cut3/$o.txt:x=(w-tw)/2:y=52:fontsize=28:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=12" $enc cut3/$o.mp4 && echo "file '$o.mp4'" >> cut3/list.txt; }
card 7 "Crossing the Alps, in the original Railroad Tycoon 3 (1.05)

The plan is the bot's. A script played it,
in one go, from January 1875 to gold in June 1896.

Each line is laid here again for the camera, in version 1.06,
from saves of that game made just before it was built.
The month and the money on screen are that game's own."
scene 00 8 "May 1876 - the first line, Bergamo to Milan, \$382,000"
scene 50 12 "January 1877 - the first train"
scene 04 8 "November 1878 - east to Verona, \$897,000"
scene 03 9 "November 1879 - Verona to Venice, \$849,000"
scene 02 8 "March 1880 - on to Portogruaro, \$399,000"
scene 01 8 "June 1880 - Trieste, \$579,000"
scene 51 12 "January 1881 - the plain earns the money for the mountains"
scene 06 9 "February 1883 - north to Trento, \$768,000"
scene 05 8 "March 1883 - Bolzano, at the foot of the pass, \$470,000"
scene 52 12 "January 1884 - trains to Trento"
scene 09 7 "July 1886 - over the Brenner to Innsbruck, \$3,002,000"
scene 08 8 "June 1887 - Rosenheim, in Germany, \$1,831,000"
scene 53 12 "January 1888 - traffic over the Alps"
scene 07 8 "March 1890 - Munich, \$679,000. The weapon trains can start"
scene 54 12 "January 1891 - trains to Munich"
scene 11 9 "February 1891 - west to Memmingen, \$910,000"
scene 12 9 "September 1891 - Rottweil, \$790,000"
scene 55 12 "January 1893 - saving for the last line"
scene 13 9 "June 1896 - Zurich, \$1,055,000. All four cities are joined"
card 6 "Gold, given by the original program.

The same script lost with two other starts:
there the shareholders threw the chairman out."
ffmpeg -nostdin -y -loglevel error -f concat -safe 0 -i cut3/list.txt -c copy cut3/alps-building.mp4; ffprobe -v error -show_entries format=duration -of csv=p=0 cut3/alps-building.mp4; ls -la cut3/alps-building.mp4
