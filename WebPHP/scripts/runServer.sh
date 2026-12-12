
export RANGE=$1
export PORT=$2

export MAIN_PAGE="$(dirname "$(dirname $(realpath "$0"))")/pages/router.php"

if [ $# -ne 2 ]; then
    echo "usage : runServer.sh <server_router_or_main_pages> <local or network> <port>"

elif [ "$RANGE" = "local" ]; then
    php -S localhost:$PORT $MAIN_PAGE

elif [ "$RANGE" = "network" ]; then
    php -S 0.0.0.0:$PORT $MAIN_PAGE

else
    echo "usage : runServer.sh <server_router_or_main_pages> <local or network> <port>"

fi