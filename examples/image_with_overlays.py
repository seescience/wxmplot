#
# show how to add read Pilatus image into numpy array

import wx
import numpy as np
import wxmplot.interactive as wi

y, x = np.mgrid[-500:500:501j, -500:500:501j]
dat = 20 * np.exp(-x*x/49.0) * np.exp(-y*y/80.0) + 0.001

frame = wi.imshow(dat, x=x[0], y=y[0], colormap='viridis',
          wintitle='wxmplot imshow')

panel = frame.panel

mask = np.zeros(dat.shape, dtype=np.int32)
mask[20:100, 20:100] = 1.0
mask[50:80, 100:140] = 1.0
mask[100:150, 50:70] = 1.0
panel.add_overlay_area(mask, label='overlay from mask', xoff=-35)

panel.add_overlay(form='rectangle', x0=90, x1=170, y0=280, y1=400,
                  label='rectangle',  xpos=180, color='#55EE88')

panel.add_overlay(form='ellipse', x0=245, y0=250, x1=60, y1=80,
                  xpos=280,    label='ellipse', color='#DDAABB')
