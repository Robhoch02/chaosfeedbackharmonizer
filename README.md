# chaosfeedbackharmonizer
# feedback_harmonizer_final.py
# Chaos Feedback Harmonizer
# ---------------------------
# This is a simple offline recreation of the effect producer Tony Visconti made with the Eventide H910 on the snare from
# David Bowie's "Low" (1977), with a twist. The sound goes around a feedback loop and gets
# pitch shifted every time it goes around, so each echo is lower than the
# one that comes before it.
# The twist: An added "chaos mode" where the logistic map picks how much each
# echo gets shifted. (This effect is deterministic, but unpredictable, hence the chaos).
# I use this program on my other portfolio project, specifically on a synare-esque synth drum crash.
#
# Pitch shifter is from scratch (no libraries). It works much like
# changing the speed of a tape, so lower pitch = longer sound.
#
# The built-in test sound is a pure tone
# (it makes the pitch dropping easier to hear), and the output is a fixed length.
# But in practice it is best used on a drum hit or other short sounds/transients for the intended effect.
#
# Requirements (install first):
#   pip install numpy soundfile
#
# To run it:
#   python feedback_harmonizer_final.py
# change the settings below to alter the sound as desired
# paste file path of desired input .wav file into input_file variable, or leave it as "None" to use built-in test tone

import numpy as np
import soundfile as sf

# also included is the output of the code when the built in test sound is used, as well as a before and after example of the effect being applied to a synare-like synth crash.
