#
# read Pilatus image into numpy array

import wx
import numpy as np
from tifffile import imread
from wxmplot import ImageFrame

dat = imread('Pilatus.tiff')

app = wx.App()
frame = ImageFrame()
frame.display(dat, contrast_level='0.05', auto_contrast=False)

panel = frame.panel

mask = np.zeros(dat.shape, dtype=np.int32)
mask[20:100, 20:100] = 1.0
panel.add_highlight_area(mask, label='background', xoff=-35)

mask = np.zeros(dat.shape, dtype=np.int32)
mask[70:150,200:280] = 1.0
panel.add_highlight_area(mask, label='peaks',  xoff=50, color='#55EE88')


frame.Show()
app.MainLoop()
