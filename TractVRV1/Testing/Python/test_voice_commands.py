import importlib.util
import os
import unittest

_LIB = os.path.join(os.path.dirname(__file__), "..", "..", "TractVRV1Lib")
_spec = importlib.util.spec_from_file_location("voice_commands", os.path.join(_LIB, "voice_commands.py"))
voice_commands = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(voice_commands)


def _device(name, inputs=1):
    return {"name": name, "max_input_channels": inputs}


class ParseTest(unittest.TestCase):
    def test_every_command_parses_from_each_vosk_phrase(self):
        for command in voice_commands.COMMANDS:
            for phrase in voice_commands.voskPhrases(command):
                self.assertEqual(voice_commands.parse(phrase), ([command], 0))

    def test_names_missing_from_the_model_parse_from_their_sound_alikes(self):
        self.assertEqual(voice_commands.parse("show left pew tame in"), (["show left putamen"], 0))
        self.assertEqual(voice_commands.parse("hide caught eight hide cod eight"), (["hide caudate", "hide caudate"], 0))
        self.assertEqual(voice_commands.parse("show pie all show right pile"), (["show pial", "show right pial"], 0))

    def test_side_word_alone_moves_the_tool(self):
        self.assertEqual(voice_commands.parse("show left"), (["left"], 1))

    def test_times_repeats_the_command_before_it(self):
        self.assertEqual(voice_commands.parse("bigger three times"), (["bigger"] * 3, 0))

    def test_one_time_runs_the_command_once(self):
        self.assertEqual(voice_commands.parse("left one time"), (["left"], 0))

    def test_times_alone_repeats_the_last_command(self):
        self.assertEqual(voice_commands.parse("ten times"), (["again"] * 10, 0))

    def test_again_times_repeats_again(self):
        self.assertEqual(voice_commands.parse("again two times"), (["again"] * 2, 0))

    def test_times_never_repeats_save_or_stop(self):
        self.assertEqual(voice_commands.parse("save bundle five times"), (["save bundle"], 0))

    def test_times_applies_to_the_command_just_before(self):
        self.assertEqual(voice_commands.parse("sphere closer two times"), (["sphere", "closer", "closer"], 0))

    def test_number_without_times_is_unknown(self):
        self.assertEqual(voice_commands.parse("bigger three"), (["bigger"], 1))

    def test_rotate_starts_the_rotation(self):
        self.assertEqual(voice_commands.parse("rotate"), (["rotation"], 0))

    def test_faster_times_steps_the_speed_each_time(self):
        self.assertEqual(voice_commands.parse("faster three times"), (["quicker rotation"] * 3, 0))

    def test_slower_alone_and_slower_rotation_match(self):
        self.assertEqual(voice_commands.parse("slower slower rotation"), (["slower rotation"] * 2, 0))

    def test_recenter_is_recognized(self):
        self.assertEqual(voice_commands.parse("recenter"), (["centre"], 0))

    def test_aliases_are_in_the_grammar(self):
        grammar = voice_commands.grammar()
        for word in ("rotate", "faster", "slower", "recenter"):
            self.assertIn(word, grammar)

    def test_ten_faster_stops_at_the_maximum(self):
        speed = voice_commands.ROTATION_START_DEG_PER_S
        for command in voice_commands.parse("faster ten times")[0]:
            speed = voice_commands.rotationSpeed(command, speed)
        self.assertEqual(speed, voice_commands.ROTATION_MAX_DEG_PER_S)

    def test_fix_unfix_and_zoom_parse(self):
        self.assertEqual(voice_commands.parse("fix un fix zoom in zoom out"), (["fix", "unfix", "zoom in", "zoom out"], 0))

    def test_zoom_in_times_repeats(self):
        self.assertEqual(voice_commands.parse("zoom in three times"), (["zoom in"] * 3, 0))

    def test_mode_commands_parse(self):
        self.assertEqual(voice_commands.parse("keyboard mode mouse mode remotes mode"),
                         (["keyboard mode", "mouse mode", "remotes mode"], 0))

    def test_chained_commands_keep_their_order(self):
        self.assertEqual(voice_commands.parse("sphere bigger bigger"), (["sphere", "bigger", "bigger"], 0))

    def test_two_word_command_wins_over_its_first_word(self):
        self.assertEqual(voice_commands.parse("slice off axial"), (["slice off", "axial"], 0))

    def test_unknown_words_are_counted(self):
        self.assertEqual(voice_commands.parse("[unk] undo [unk]"), (["undo"], 2))

    def test_british_spelling_maps_to_vosk_words(self):
        self.assertEqual(voice_commands.parse("color radial center"), (["colour radial", "centre"], 0))

    def test_two_word_size_commands_win_over_one_word(self):
        self.assertEqual(voice_commands.parse("bigger number smaller closer further"),
                         (["bigger number", "smaller", "closer", "further"], 0))

    def test_scheme_name_alone_picks_the_colouring(self):
        self.assertEqual(voice_commands.parse("clusters"), (["colour clusters"], 0))
        self.assertEqual(voice_commands.parse("color length radial"), (["colour length", "colour radial"], 0))

    def test_rotation_commands_parse_in_a_chain(self):
        self.assertEqual(voice_commands.parse("rotation quicker rotation slower rotation stop rotation"),
                         (["rotation", "quicker rotation", "slower rotation", "stop rotation"], 0))

    def test_stop_rotation_and_stop_session_stay_apart(self):
        self.assertEqual(voice_commands.parse("stop rotation stop session"), (["stop rotation", "stop session"], 0))

    def test_grammar_lists_each_phrase_once_and_unknown(self):
        grammar = voice_commands.grammar()
        self.assertEqual(len(grammar), len(set(grammar)))
        self.assertEqual(grammar[-1], "[unk]")
        self.assertIn("clusters", grammar)
        self.assertIn("color clusters", grammar)


class MenuRowTest(unittest.TestCase):
    def test_row_name_is_a_command(self):
        self.assertEqual(voice_commands.parse("fiber features")[0], ["fiber features"])

    def test_longer_command_still_wins_over_its_row(self):
        self.assertEqual(voice_commands.parse("fibers on")[0], ["fibers on"])
        self.assertEqual(voice_commands.parse("load bundle")[0], ["load bundle"])

    def test_us_spelling_reaches_the_colouring_row(self):
        self.assertEqual(voice_commands.parse("coloring by")[0], ["colouring by"])

    def test_again_does_not_repeat_a_row_pick(self):
        sequencer = voice_commands.Sequencer()
        sequencer.resolve("thicker", 0.0)
        sequencer.resolve("opacity", 1.0)
        self.assertEqual(sequencer.resolve("again", 2.0)[0], "thicker")

    def test_every_row_phrase_is_in_the_grammar(self):
        grammar = set(voice_commands.grammar())
        for command in voice_commands.MENU_ROW_COMMANDS:
            self.assertTrue(set(voice_commands.voskPhrases(command)) & grammar, command)


class NamedTargetTest(unittest.TestCase):
    def test_name_without_side_covers_both_sides(self):
        self.assertEqual(voice_commands.namedTarget("show hippocampus"),
                         ("structures", True, {"Left-Hippocampus", "Right-Hippocampus"}))

    def test_side_picks_one_structure(self):
        self.assertEqual(voice_commands.namedTarget("hide left amygdala"), ("structures", False, {"Left-Amygdala"}))

    def test_cerebellum_covers_cortex_and_white_matter(self):
        self.assertEqual(voice_commands.namedTarget("show right cerebellum"),
                         ("structures", True, {"Right-Cerebellum-Cortex", "Right-Cerebellum-White-Matter"}))

    def test_brainstem_has_no_side(self):
        self.assertEqual(voice_commands.namedTarget("show brainstem"), ("structures", True, {"Brain-Stem"}))
        self.assertNotIn("show left brainstem", voice_commands.COMMANDS)

    def test_white_names_the_orig_surface(self):
        self.assertEqual(voice_commands.namedTarget("hide left white"), ("surfaces", False, {"lh.orig"}))
        self.assertEqual(voice_commands.namedTarget("show pial"), ("surfaces", True, {"lh.pial", "rh.pial"}))

    def test_fixed_command_has_no_target(self):
        self.assertIsNone(voice_commands.namedTarget("structures all"))


class SequencerTest(unittest.TestCase):
    def setUp(self):
        self.sequencer = voice_commands.Sequencer()

    def test_again_repeats_the_last_command(self):
        self.sequencer.resolve("slice up", 0.0)
        self.assertEqual(self.sequencer.resolve("again", 1.0), ("slice up", None))
        self.assertEqual(self.sequencer.resolve("again", 2.0), ("slice up", None))

    def test_again_with_nothing_before_runs_nothing(self):
        self.assertEqual(self.sequencer.resolve("again", 0.0), (None, "nothing to repeat"))

    def test_again_skips_update_fiber_and_save(self):
        self.sequencer.resolve("bigger", 0.0)
        self.sequencer.resolve("update fiber", 1.0)
        self.sequencer.resolve("save bundle", 2.0)
        self.assertEqual(self.sequencer.resolve("again", 3.0), ("bigger", None))

    def test_confirm_inside_the_window_stops(self):
        self.assertEqual(self.sequencer.resolve("stop session", 10.0), ("stop session", "say 'confirm' to stop"))
        self.assertEqual(self.sequencer.resolve("confirm", 10.0 + voice_commands.CONFIRM_SECONDS), ("confirm", None))

    def test_confirm_after_the_window_does_nothing(self):
        self.sequencer.resolve("stop session", 10.0)
        self.assertEqual(self.sequencer.resolve("confirm", 10.1 + voice_commands.CONFIRM_SECONDS),
                         (None, "nothing to confirm"))

    def test_menu_pick_arms_the_stop_voice_confirms(self):
        self.sequencer.armStop(10.0)
        self.assertTrue(self.sequencer.stopArmed(11.0))
        self.assertEqual(self.sequencer.resolve("confirm", 12.0), ("confirm", None))

    def test_voice_stop_arms_the_menu_row_until_the_window_ends(self):
        self.sequencer.resolve("stop session", 10.0)
        self.assertTrue(self.sequencer.stopArmed(10.0 + voice_commands.CONFIRM_SECONDS))
        self.assertFalse(self.sequencer.stopArmed(10.1 + voice_commands.CONFIRM_SECONDS))

    def test_increase_and_decrease_repeat_with_times(self):
        self.assertEqual(voice_commands.parse("increase three times"), (["increase"] * 3, 0))
        self.sequencer.resolve("decrease", 0.0)
        self.assertEqual(self.sequencer.resolve("again", 1.0), ("decrease", None))

    def test_other_command_cancels_the_stop(self):
        self.sequencer.resolve("stop session", 10.0)
        self.sequencer.resolve("bigger", 11.0)
        self.assertEqual(self.sequencer.resolve("confirm", 12.0), (None, "nothing to confirm"))

    def test_confirm_runs_once(self):
        self.sequencer.resolve("stop session", 10.0)
        self.sequencer.resolve("confirm", 11.0)
        self.assertEqual(self.sequencer.resolve("confirm", 12.0), (None, "nothing to confirm"))

    def test_again_never_repeats_stop_or_confirm(self):
        self.sequencer.resolve("stop session", 10.0)
        self.assertEqual(self.sequencer.resolve("again", 11.0), (None, "nothing to repeat"))


class RotationSpeedTest(unittest.TestCase):
    def test_quicker_and_slower_step_by_one_and_a_half(self):
        start = voice_commands.ROTATION_START_DEG_PER_S
        self.assertEqual(start, 15.0)
        self.assertAlmostEqual(voice_commands.rotationSpeed("quicker rotation", start), 22.5)
        self.assertAlmostEqual(voice_commands.rotationSpeed("slower rotation", start), 10.0)

    def test_speed_stays_between_the_limits(self):
        self.assertEqual(voice_commands.rotationSpeed("quicker rotation", 80.0), 90.0)
        self.assertEqual(voice_commands.rotationSpeed("slower rotation", 6.0), 5.0)

    def test_start_and_stop_keep_the_speed(self):
        self.assertEqual(voice_commands.rotationSpeed("rotation", 33.75), 33.75)
        self.assertEqual(voice_commands.rotationSpeed("stop rotation", 33.75), 33.75)


class RecapTest(unittest.TestCase):
    def test_recap_names_every_word_of_every_command(self):
        words = " ".join(voice_commands.recapRows()).lower().replace(",", " ").replace(":", " ").split()
        for command in voice_commands.COMMANDS:
            if command in voice_commands.MENU_ROW_COMMANDS:
                continue
            for word in command.split():
                self.assertIn(word, words, command)

    def test_recap_tells_how_to_pick_a_menu_row(self):
        self.assertTrue(any("row" in row for row in voice_commands.recapRows()))

    def test_rows_fit_the_panel(self):
        for row in voice_commands.recapRows():
            self.assertLessEqual(len(row), voice_commands.RECAP_ROW_CHARS, row)

    def test_repeated_first_word_is_said_once(self):
        self.assertIn("Load: load bundle, subject", voice_commands.recapRows())

    def test_repeated_last_word_is_said_once(self):
        self.assertIn("Rotation: rotation, quicker, slower, stop", voice_commands.recapRows())

    def test_colour_rows_show_the_short_names(self):
        self.assertIn("Colour: distinct, clusters", voice_commands.recapRows())


class PickMicrophoneTest(unittest.TestCase):
    def test_headset_microphone_wins_over_default(self):
        devices = [_device("Microphone Array (Realtek)"), _device("Headset Microphone (Oculus Virt")]
        self.assertEqual(voice_commands.pickMicrophone(devices, 0), (1, "Headset Microphone (Oculus Virt"))

    def test_output_only_oculus_device_is_skipped(self):
        devices = [_device("Oculus Speakers", inputs=0), _device("Microphone Array (Realtek)")]
        self.assertEqual(voice_commands.pickMicrophone(devices, 1), (1, "Microphone Array (Realtek)"))

    def test_no_input_gives_none(self):
        self.assertEqual(voice_commands.pickMicrophone([_device("Speakers", inputs=0)], 0), (None, None))


if __name__ == "__main__":
    unittest.main()
