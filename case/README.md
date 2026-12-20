
This is a remix of the [Qt Py Snap Fit Case](https://learn.adafruit.com/qt-py-snap-fit-case/overview) for housing the QtPy + I2S audio BFF + oval speaker.

<img src="fusion-model.png">

It is slightly longer and taller, designed to hold QtPy with the audio BFF. The speaker cable is very short (~2 cm) so the tolerances are quite strict.
There is no snap fit - instead the holder is present on both bottom and top lid. There, the soldering has to be taken into account as it overlaps with the round corners of the holder.

## Print parameters

The printing should be done using similar parameters as the QtPy case:
  - PLA filament 220C extruder
  - 0.2 layer height
  - grid pattern infill 15% density
  - ironing used only for the speaker mount
    - specifically for the top of the upper step so that the speaker adhesive attaches well
  - Arachne generator
  - 60mm/s print speed
  - 60C heated bed
  - perimeter/wall thickness 2
  - no supports / brim

In my case the parameter set was called "0.2 STRUCTURAL".

Took me multiple of iterations of prints to get the dimensions/tolerances/printing right. Specifically 3 for the speaker mount
and 1 for the case.

Printed on Prusa MK4S and Prusa Core One, slicing done in PrusaSlicer.

## Assembly/mount

1. Use the nylon screws to attach the speaker to the mount and to the top of the case.
2. Insert the QtPy+BFF
3. Close the top lid.
4. Attach to a surface using screws with 3 mm diameter.

## Lessons learned

### Printing

#### Speaker mount

The speaker mount is designed to have the same dimensions as the base of the [Adafruit STEMMA Speaker](https://www.adafruit.com/product/3885),
with a bit of a step so that the speaker actually touches the top lid, for the vibrations caused by the speaker to resonate more.

The first print of the speaker mount was done on Prusa MINI with 0.6 nozzle. The holes are supposed to have 2.2 mm diameter, however the print with PLA had only ~1 mm.
It seems the holes being so close to the edge hit some sort of limit.

When slicing, the difference between using 0.4 and 0.6 nozzle is apparent even when slicing for Prusa CORE One:

<img src="speaker-slice-0.4_nozzle.png">

<img src="speaker-slice-0.6_nozzle.png">

Another idea would be to decrease the number of perimeters from 2 to 1. With that property it is evident when going from 1st layer to 2nd layer the diameter of the hole got smaller to make way for the infill:

<img src="speaker-mount-1w-1st.png">

<img src="speaker-mount-1w-2nd.png">

However this happens also when the hole is not so close to the edge. Further, printing with 0.4 nozzle did not help.
Here are the results of 0.4 (green) and 0.6 (turquoise) prints done on Prusa MINI:

<img src="speaker_mount-0.4-vs-0.6.jpg">

This also disproved my hypothesis about the reduced diameter being caused by the holes being too close to the edge.

In the end I increased the diameter of the hole in the design from 2.2 mm to 3 mm.
