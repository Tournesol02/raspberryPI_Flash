# install tools

On linux :
sudo apt update
sudo apt install php php-sqlite3 php-common

On Windows :
winget install PHP.PHP.8.6
Go to the php install directory and edit php.ini-development, 
uncommenting the lines "extension_dir=./ext" and "extension=sqlite3" and renaming the file to php.ini


# Start the PHP server

php -S 0.0.0.0:8000 pages/router.php from WebPHP folder

The authenticated session dashboard is available at `/dashboard`. Its PHP page reads
sessions from `statistics/memomove_logs` and serves the generated images through the
same PHP session. Starting an analysis still requires Python 3 plus `numpy` and
`matplotlib`, and the PHP server account must be able to use `exec()`, run
`python3` (or the interpreter named by `MEMOMOVE_PYTHON`) and write to
`statistics/memomove_logs`.

or you can start using scripts/runserver.sh :

bash runServer.sh  local 8000 : run in local with port 8000
bash runServer.sh  network 8000 : run in network with port 8000

# In PowerShell, run as Administrator: forward Windows port 8000 to WSL
# Get the current WSL IP with: wsl hostname -I

netsh interface portproxy add v4tov4 listenaddress=0.0.0.0 listenport=8000 connectaddress=<WSL_IP> connectport=8000

# Remove the port forwarding rule

netsh interface portproxy delete v4tov4 listenaddress=0.0.0.0 listenport=8000

# Windows Firewall

Go to the advenced Windows defender firewell settings, create and enable an inbound TCP rule for local port 8000.

# Check a firewall rule

Get-NetFirewallRule -DisplayName "<rule name>"

# Access from a phone

Connect the phone and Windows PC to the same Wi-Fi or hotspot.
Open http://<WINDOWS_WIFI_IP>:8000 on the phone.

Some residential networks block communication between connected devices.
If that happens, try a private hotspot that both devices can join, 4G can do it.


# website

What web pages should be created for geicar project

1. welcome page

The welcome pages should contain a little description of what is MemoMove

A login button to identify a nurse (avoid that a lot of people modify data at same time)

a footer with contacts


2. login page

a little sentence to indicate that the visitor has to fill in form with his credentials to connect to the website and access the game settings or ancien player data

2 forms that ask for nurse name or patient name or both and password

a button for submit it to the server


3. main page

should contains a vertical menu containing setting button, data button, a button for website setting (dark mode for example).

a logout button which get the user back to the welcome page
a centered text with name of the nurse
a upper section that contains the name of the project, MemoMove

4. setting page

for a nurse, contains every existing rules that he/she created. When she select a rule (by name), print in details all the parameter and rules starting from json config (a file that contains a rules that belongs to the nurse)

give also the possibility to create a new rule. (new pages or js only)
so give access to creating section, so maybe a pages with a lot of form to fill in and options to select, and after validation parse the rule in json file
