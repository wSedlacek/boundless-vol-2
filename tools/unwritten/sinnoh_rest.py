"""One suspended Frontier challenge, resumed at its original reception desk."""

import struct

from tools.unwritten.story_scripts import CMP_EQ, CMP_NE, UNWRITTEN_WORK_STORY_ACTION as ACTION


def _ask(sb, uid, line):
    sb.actor_msg(line, uid)
    sb.yes_no()
    sb.actor_msg_close()
    sb.work_cmp_const(0x8020, 0)


def _save(sb, success):
    sb.emit(struct.pack("<2H", 0x137, 0x801A))
    sb.work_cmp_const(0x801A, 1)
    sb.jump_if(CMP_EQ, success)


def entry(sb, facility, uid, message, resume, cleanup, bye):
    sb.work_set_const(ACTION, 0x2D2)
    sb.work_cmp_const(ACTION, 0)
    sb.jump_if(CMP_EQ, "rest_new")
    sb.work_cmp_const(ACTION, facility)
    sb.jump_if(CMP_EQ, "rest_here")
    sb.say(message("Please return to the facility\nwhere you took a break."), uid)
    sb.jump(bye)
    sb.label("rest_here")
    _ask(sb, uid, message("Save the game and resume\nyour challenge?"))
    sb.jump_if(CMP_NE, "rest_retire")
    sb.emit(struct.pack("<H", 0x1E6))
    sb.work_set_const(ACTION, 0x2D4)
    sb.work_cmp_const(ACTION, 0)
    sb.jump_if(CMP_EQ, "rest_invalid")
    _save(sb, resume)
    sb.work_set_const(ACTION, 0x2D6)
    sb.say(message("The save failed. Please try again."), uid)
    sb.jump(cleanup)
    sb.label("rest_invalid")
    sb.say(message("We couldn’t restore your team.\nCheck your party and try again."), uid)
    sb.jump(cleanup)
    sb.label("rest_retire")
    _ask(sb, uid, message("Retire from the challenge?\nThis will end your streak."))
    sb.jump_if(CMP_NE, bye)
    sb.work_set_const(ACTION, 0x2D7)
    sb.jump(bye)
    sb.label("rest_new")


def offer(sb, uid, message, resume, cleanup):
    sb.list_menu_top_right(cancellable=1)
    sb.list_menu_add(message("Keep battling"), 0)
    sb.list_menu_add(message("Save and rest"), 1)
    sb.list_menu_show()
    sb.work_cmp_const(0x8020, 1)
    sb.jump_if(CMP_NE, resume)
    sb.work_set_const(ACTION, 0x2D3)
    sb.work_cmp_const(ACTION, 0)
    sb.jump_if(CMP_EQ, "rest_failed")
    _save(sb, "rest_saved")
    sb.work_set_const(ACTION, 0x2D5)
    sb.label("rest_failed")
    sb.say(message("We couldn’t save your progress.\nYour challenge will continue."), uid)
    sb.jump(resume)
    sb.label("rest_saved")
    sb.say(message("Game saved. Speak to me again\nto resume your challenge."), uid)
    sb.jump(cleanup)
