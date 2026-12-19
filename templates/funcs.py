import random
import string

from typing import Tuple, Optional, Dict, Any
from emoji import purely_emoji
from templates.database import baseDB
from templates.const import WATERMARK

from aiogram.types import Message, StickerSet
from aiogram.exceptions import TelegramBadRequest

def parse_emoji(chars: str) -> list[str]:
    if purely_emoji(chars):
        return [chars]
    return []

def extract_custom_emoji_id(message: Message) -> Optional[str]:
    if not message.entities:
        return None
    for entity in message.entities:
        if entity.type == "custom_emoji" and entity.custom_emoji_id:
            return entity.custom_emoji_id
    return None

def full_pack_name(packid: str) -> str:
    watermark = str(WATERMARK)
    if packid.lower().endswith(watermark.lower()):
        return packid
    return packid + watermark

async def get_sticker_set_or_none(get_sticker_set, packid: str) -> Optional[StickerSet]:
    try:
        return await get_sticker_set(packid)
    except TelegramBadRequest as e:
        if "STICKERSET_INVALID" in str(e):
            return None
        raise

async def pack_exists(get_sticker_set, packid: str) -> bool:
    return (await get_sticker_set_or_none(get_sticker_set, packid)) is not None

async def delete_non_existent(get_sticker_set, user: baseDB.User) -> None:
    to_pop = []
    for pname in list(user["packs"]):
        sticker_set = await get_sticker_set_or_none(get_sticker_set, full_pack_name(pname))
        if sticker_set is None:
            to_pop.append(pname)
        else:
            user.sync_pack(pname, sticker_set.title)
    for pname in to_pop:
        user.delete_pack(pname)

async def sync_missing_packs(get_sticker_set, user: baseDB.User) -> None:
    existing_ids = {next(iter(p)) for p in user.get_packs()}
    for pname in list(user["packs"]):
        if pname in existing_ids:
            continue
        sticker_set = await get_sticker_set_or_none(get_sticker_set, full_pack_name(pname))
        if sticker_set is not None:
            user.sync_pack(pname, sticker_set.title)
   
async def get_create_add_info(user: baseDB.User) -> Tuple[str, str, Optional[str], Optional[str]]:

    pack_name = user["name"]
    assert pack_name
    pack_name_plus = full_pack_name(pack_name)
    title = user["title"]
    emoji = user["emoji"]

    return pack_name, pack_name_plus, title, emoji

async def has_stickers(packid: str, get_sticker_set) -> bool:
    sticker_set: StickerSet = await get_sticker_set(full_pack_name(packid))
    return not not sticker_set.stickers # It for some reason faster than bool(obj) in 2 times
    # https://stackoverflow.com/questions/25594231/why-is-not-faster-than-bool-in-python-or-speed-of-python-functions-vs-s

def random_string(L: int = 10) -> str:
    return ''.join(random.choices(string.ascii_uppercase + string.ascii_lowercase, k=L))

def convert_pack_sql(data: Tuple[Any, ...]) -> Dict[str, Any]:
    return {
            "packid": data[0],
            "title": data[1],
            "adm": data[2],
            "members": data[3],
            "status": data[4],
            "password": data[5]
            }
    
def convert_user_sql(data: Tuple[Any, ...]) -> Dict[str, Any]:
    return {
            "userid": data[0],
            "packs": data[1],
            "username": data[2],
            "language": data[3],
            "name": data[4],
            "title": data[5],
            "emoji": data[6],
            "stickers": data[7],
            "emojis": data[8],
            "sticker": data[9],
            "image": data[10],
            "first_name": data[11],
            "email": data[12],
            }

def convert_user_sql_website(data: Tuple[Any, ...]) -> Dict[str, Any]:
    return {
            "email": data[0],
            "banned": data[1],
            "telegram": data[2]
            }