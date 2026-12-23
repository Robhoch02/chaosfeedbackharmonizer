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


# ----------------------------------------------------------
# SETTINGS - change these and see what happens
# ----------------------------------------------------------

input_file = None      # path to a .wav of an audio file, or None to use the built-in test tone
sample_rate = 44100     # samples per second (only used for the test tone, a file brings its own)
buffer_seconds = 4      # fixed length of the output in seconds (anything that runs past the end gets cut off, so make this bigger for a long input file, more echoes, or shifting further down)

tone_freq = 220         # pitch of the built-in test tone in Hz (this is the note A3)
tone_seconds = 0.5      # how long the built-in tone lasts

num_echoes = 8          # how many times the sound goes around the loop
delay_ms = 250          # time between echoes in milliseconds
decay = 0.7             # how loud each echo is compared to the one before it (I advise keeping this under 1.0!)
shift_per_echo = -2.0   # semitones to shift each echo (negative = lower)

# chaos mode: the logistic map picks the shift for each echo (not random, but rather unpredictable)
use_chaos = False
chaos_r = 3.9           # the "r" in the logistic map. Under about 3.57 it manifests in a steady pattern, over that it's increasingly quite chaotic
chaos_max_shift = -3.0  # the biggest shift chaos mode can pick (in semitones)

output_file = "output.wav"

debug = False           # True prints each echo's length and a quick pitch check
make_plot = False       # True shows a spectrogram of the result (needs: pip install matplotlib)


# ----------------------------------------------------------
# 1. Getting a sound to process
# ----------------------------------------------------------

def make_tone(freq, seconds):
    # makes a test tone: a sine wave that fades out
    # a pure tone makes it easy to hear the pitch dropping

    # t is the time in seconds for every sample
    t = np.arange(int(sample_rate * seconds)) / sample_rate

    # a sine wave that dies away
    tone = np.sin(2 * np.pi * freq * t) * np.exp(-t * 6)
    return tone


def load_sound(path):
    # returns the audio and the sample rate
    # if path is None then use the test tone
    if path is None:
        return make_tone(tone_freq, tone_seconds), sample_rate

    audio, sr = sf.read(path)

    # if the file is stereo, average the 2 channels to convert it to mono
    if audio.ndim == 2:
        audio = audio.mean(axis=1)

    return audio, sr


# ----------------------------------------------------------
# 2. The pitch shifter
# ----------------------------------------------------------

def resample_shift(audio, semitones):
    # shifts the pitch by reading through the audio faster or slower,
    # just like changing the speed of a tape
    # shifting down makes the sound longer, shifting up makes it shorter

    ratio = 2 ** (semitones / 12)    # for example -1 semitone gives about 0.944

    old_positions = np.arange(len(audio))                # 0, 1, 2, 3, ...
    new_positions = np.arange(0, len(audio) - 1, ratio)  # 0, 0.944, 1.888, ...

    # np.interp guesses the value at the positions that are in between
    # the real samples
    new_audio = np.interp(new_positions, old_positions, audio)
    return new_audio


def find_pitch(audio):
    # rough pitch check, only used when debug is True
    # gives back the strongest frequency in the sound in Hz
    spectrum = np.abs(np.fft.rfft(audio))
    strongest_bin = np.argmax(spectrum)
    peak_value = spectrum[strongest_bin]
    # print(strongest_bin, peak_value)
    return strongest_bin * sample_rate / len(audio)


# ----------------------------------------------------------
# 3. The logistic map (for chaos mode)
# ----------------------------------------------------------

def logistic_map(r, n, x0=0.5):
    # gives back n numbers from the logistic map: x_next = r * x * (1 - x)
    # the numbers always stay between 0 and 1
    # when r is around 2 to 3 the numbers create a steady pattern
    # when r is above about 3.57 they jump around and cant be predicted (hence "chaos")
    # even though the formula is always the same (it is thus actually deterministic)
    values = []
    x = x0
    for i in range(n):
        x = r * x * (1 - x)
        values.append(x)
    return values


# ----------------------------------------------------------
# 4. The feedback harmonizer
# ----------------------------------------------------------

def add_echo(buffer, audio, start):
    # adds audio into the buffer, starting at sample number start
    # anything that would run past the end of the buffer gets cut off
    if start >= len(buffer):
        print("  (echo starts after the end of the buffer, so it is dropped)")
        return
    end = min(start + len(audio), len(buffer))
    if end - start < len(audio):
        print("  (echo is cut off at the end of the buffer)")
    buffer[start:end] += audio[:end - start]


def feedback_harmonizer(dry, shifts, delay_ms, decay):
    # dry is the original sound
    # shifts is a list of the semitones to shift on each trip around the loop
    # delay_ms is the time between echoes, decay is how much quieter each echo is

    # change the delay time from milliseconds into samples
    delay_samples = int(sample_rate * delay_ms / 1000)

    # make the output: a fixed length array of zeros
    # (the dry sound and every echo get added into it)
    out = np.zeros(int(sample_rate * buffer_seconds))
    add_echo(out, dry, 0)    # the dry sound starts at 0
    echo = dry

    for i in range(len(shifts)):
        # feedback: shift the PREVIOUS echo and not the
        # original, so the shifts add up every time around the loop
        echo = resample_shift(echo, shifts[i]) * decay

        if debug:
            # lower echoes are longer, so with a negative shift these keep growing
            print("echo", i + 1, ":", len(echo), "samples long")

        add_echo(out, echo, delay_samples * (i + 1))

    return out


# ----------------------------------------------------------
# 5. Run the full program
# ----------------------------------------------------------

# load the sound (or make the test tone if there is no input file)
dry, sr = load_sound(input_file)
sample_rate = sr    # use the file's sample rate from here on (the functions above read sample_rate)
delay_samples = int(sample_rate * delay_ms / 1000)

if debug:
    # quick check: going down 12 semitones (1 octave) should halve the pitch and double the length
    # (the pitch part only really means something for a tone, for a drum hit its more of a rough guess)
    octave_down = resample_shift(dry, -12)
    print("check: -12 semitones is", round(len(octave_down) / len(dry), 2),
          "times as long and", round(find_pitch(octave_down), 1),
          "Hz (started at", round(find_pitch(dry), 1), "Hz)")

# works out how many semitones to shift on each trip around the loop
if use_chaos:
    # the chaos values are between 0 and 1 so multiply by the max shift
    # to get a shift between 0 and chaos_max_shift
    shifts = []
    for x in logistic_map(chaos_r, num_echoes):
        shifts.append(chaos_max_shift * x)
else:
    # normal mode: every echo gets the same shift
    shifts = [shift_per_echo] * num_echoes

# print the shifts rounded to 2 decimal places so they can be seen
print("Shift per echo (semitones):", np.round(shifts, 2))

wet = feedback_harmonizer(dry, shifts, delay_ms, decay)

# normalize so the loudest point falls just under full volume to prevent clipping
loudest = np.max(np.abs(wet))
wet = wet / loudest * 0.9

sf.write(output_file, wet, sample_rate)
print(f"Saved {output_file} ({len(wet) / sample_rate:.2f} seconds)")

if make_plot:
    # show a spectrogram, the pitch should step downwards over time
    import matplotlib.pyplot as plt
    # the silent part of the buffer is exactly zero, which makes matplotlib warn
    # about "log of zero" (it's harmless, so we switch that warning off here)
    with np.errstate(divide="ignore"):
        plt.specgram(wet, NFFT=4096, noverlap=2048, Fs=sample_rate)
    plt.ylim(0, 500)
    plt.xlabel("time (seconds)")
    plt.ylabel("frequency (Hz)")
    plt.title("Feedback harmonizer")
    plt.show()
