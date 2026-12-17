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
    def test_every_command_parses_from_its_vosk_phrase(self):
        for command in voice_commands.COMMANDS:
            self.assertEqual(voice_commands.parse(voice_commands.voskPhrase(command)), ([command], 0))

    def test_chained_commands_keep_their_order(self):
        self.assertEqual(voice_commands.parse("sphere bigger bigger"), (["sphere", "bigger", "bigger"], 0))

    def test_two_word_command_wins_over_its_first_word(self):
        self.assertEqual(voice_commands.parse("slice off axial"), (["slice off", "axial"], 0))

    def test_unknown_words_are_counted(self):
        self.assertEqual(voice_commands.parse("[unk] undo [unk]"), (["undo"], 2))

    def test_british_spelling_maps_to_vosk_words(self):
        self.assertEqual(voice_commands.parse("color radial center"), (["colour radial", "centre"], 0))

    def test_two_word_size_commands_win_over_one_word(self):
        self.assertEqual(voice_commands.parse("bigger number smaller tool closer"),
                         (["bigger number", "smaller", "tool closer"], 0))

    def test_scheme_name_alone_picks_the_colouring(self):
        self.assertEqual(voice_commands.parse("clusters"), (["colour clusters"], 0))
        self.assertEqual(voice_commands.parse("color length radial"), (["colour length", "colour radial"], 0))

    def test_grammar_lists_each_phrase_once_and_unknown(self):
        grammar = voice_commands.grammar()
        self.assertEqual(len(grammar), len(set(grammar)))
        self.assertEqual(grammar[-1], "[unk]")
        self.assertIn("clusters", grammar)
        self.assertIn("color clusters", grammar)


class RecapTest(unittest.TestCase):
    def test_recap_names_every_command(self):
        words = " ".join(voice_commands.recapRows())
        for command in voice_commands.COMMANDS:
            self.assertIn(command.removeprefix("colour "), words)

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
