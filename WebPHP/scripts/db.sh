export CMD="$1"

if [ "$CMD" = "create" ]; then
    sqlite3 data/users.db < scripts/createdb.sql
elif [ "$CMD" = "delete" ]; then
    rm ./data/*.db
fi
