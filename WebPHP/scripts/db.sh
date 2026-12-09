export CMD="$1"

if [ "$CMD" = "create" ]; then
    touch data/effective_game_settings.json
    sqlite3 data/users.db < scripts/createdb.sql
elif [ "$CMD" = "delete" ]; then
    rm ./data/*
fi
