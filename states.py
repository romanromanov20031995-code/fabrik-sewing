from aiogram.fsm.state import State, StatesGroup


class OrderForm(StatesGroup):
    item = State()
    photo = State()
    fabric = State()
    sizes = State()
    deadline = State()
    budget = State()
    confirm = State()


class AdminComment(StatesGroup):
    waiting_comment = State()
