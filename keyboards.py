from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="📝 Оставить заявку"))
    builder.add(KeyboardButton(text="📦 Мои заказы"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)


def cancel_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="❌ Отмена"))
    return builder.as_markup(resize_keyboard=True)


def skip_cancel_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="⏭ Пропустить"))
    builder.add(KeyboardButton(text="❌ Отмена"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)


def confirm_order_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="✅ Отправить заявку", callback_data="order_submit"))
    builder.add(InlineKeyboardButton(text="🔄 Начать заново", callback_data="order_restart"))
    builder.adjust(1)
    return builder.as_markup()


def admin_order_keyboard(order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="✅ Принять", callback_data=f"admin_accept_{order_id}"))
    builder.add(InlineKeyboardButton(text="❓ Уточнить", callback_data=f"admin_clarify_{order_id}"))
    builder.add(InlineKeyboardButton(text="❌ Отклонить", callback_data=f"admin_reject_{order_id}"))
    builder.add(InlineKeyboardButton(text="🗑 Удалить", callback_data=f"admin_delete_{order_id}"))
    builder.adjust(2)
    return builder.as_markup()


def admin_panel_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="🆕 Новые заявки", callback_data="admin_list_new"))
    builder.add(InlineKeyboardButton(text="✅ Принятые", callback_data="admin_list_accepted"))
    builder.add(InlineKeyboardButton(text="❌ Отклонённые", callback_data="admin_list_rejected"))
    builder.add(InlineKeyboardButton(text="📋 Все заявки", callback_data="admin_list_all"))
    builder.adjust(2)
    return builder.as_markup()


def status_label(status: str) -> str:
    labels = {
        "new": "🆕 Новая",
        "accepted": "✅ Принята",
        "clarify": "❓ Уточнение",
        "rejected": "❌ Отклонена",
    }
    return labels.get(status, status)
