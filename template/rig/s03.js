// The close-up without the video model: anime NAME rig s03. Eyes first, then the head, the hair follows by itself. What is not named here (breath, small glances) runs as idle motion.
export function act(f, s) {
  const up = s.ease(f, 8, 20), smile = s.ease(f, 30, 38)                          // she looks down to the city, finds us, and is glad
  const lid = s.blink(f, 12) * (1 - smile)
  return {
    EyeBallX: 0.7 * (1 - s.ease(f, 4, 8)), EyeBallY: -0.6 * (1 - s.ease(f, 4, 8)), EyeLOpen: lid, EyeROpen: lid, EyeLSmile: smile, EyeRSmile: smile,
    AngleX: 14 * (1 - up), AngleY: -12 * (1 - up) + 4 * smile, AngleZ: -5 * smile, BrowLY: 0.4 * smile, BrowRY: 0.4 * smile, MouthForm: 0.9 * smile, MouthOpenY: 0,
  }
}
