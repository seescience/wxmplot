#
# show how to add read Pilatus image into numpy array

import wx
import numpy as np
import wxmplot.interactive as wi

y, x = np.mgrid[-500:500:501j, -500:500:501j]
dat = 7 * np.exp(-x*x/350.0) * np.exp(-y*y/450.0)
dat += 3 * np.exp(-(x-240)*(x-240)/1500.0) * np.exp(-(y-350)*(y-350)/1850.0)
dat += 2 * np.exp(-(x-300)*(x-300)/1500.0) * np.exp(-(y-320)*(y-320)/1850.0)
dat += 1.5 * np.exp(-(x-320)*(x-320)/1500.0) * np.exp(-(y-280)*(y-280)/1850.0)
dat += np.random.normal(size=x.size, scale=0.5).reshape(dat.shape)

frame = wi.imshow(dat, x=x[0], y=y[0], colormap='cividis',
          wintitle='image with overlay')

panel = frame.panel

mask = np.zeros(dat.shape, dtype=np.int32)
mask[20:100, 20:100] = 1.0
mask[50:80, 100:110] = 1.0
mask[100:140, 40:80] = 1.0
panel.add_overlay_area(mask, label='overlay from mask', xoff=70)

panel.add_overlay(form='rectangle', x0=90, x1=170, y0=280, y1=400,
                  label='rectangle',  xpos=180, color='#55EE88')

panel.add_overlay(form='ellipse', x0=245, y0=250, x1=60, y1=80,
                  xpos=280,    label='ellipse', color='#DDAABB')
