import wx
import wx.lib.colourselect as csel
import wx.lib.scrolledpanel as scrolled
import wx.dataview as dv

from math import log10
from colorsys import rgb_to_hsv, hsv_to_rgb
import numpy as np

import yaml

from matplotlib.colors import to_hex
from matplotlib.ticker import FuncFormatter

from wxutils import (get_cwd, LabeledTextCtrl, TextCtrl, SimpleText,
                     Button, Check, Choice, HLine, FloatSpin, MenuItem,
                     flatnotebook, get_color, set_color)

from .colors import register_custom_colormaps, hexcolor, hex2rgb, mpl_color
from .config import ifnot_none
from .plotconfigframe import autopack

DVSTYLE = dv.DV_SINGLE|dv.DV_VERT_RULES|dv.DV_ROW_LINES

def get_mpl_cmaps():
    try:
        from matplotlib import colormaps
        return dict(colormaps)
    except ImportError:
        pass

    import matplotlib.cm as cmap
    colormaps = {}
    for m in dir(cmap):
        skip = m.startswith('_')
        for meth in ('ColormapRegistry', 'Mapping', 'ScalarMappable',
                     'bivar_cmaps', 'cmaps_listed', 'colors', 'datad',
                     'get_cmap', 'mpl', 'multivar_cmaps'):
            if m == meth:
                skip = False
        if not skip:
            colormaps[m] = getattr(cmap, m)
    return colormaps

_cmaps  = register_custom_colormaps()
_cmaps.update(get_mpl_cmaps())

ColorMaps = {}  # dict of all colormaps, including reversed


for cname in ('gray', 'coolwarm', 'viridis', 'civids', 'inferno', 'plasma',
              'magma', 'cividis', 'berlin', 'managua', 'vanimo', 'turbo',
              'cool', 'hot', 'bone', 'Wistia', 'Grays', 'Purples', 'Blues',
              'Greens', 'Oranges', 'Reds', 'red_white', 'green_white',
              'blue_white','YlOrBr', 'YlOrRd', 'OrRd', 'PuRd', 'RdPu',
              'BuPu', 'GnBu', 'PuBu', 'YlGnBu', 'PuBuGn', 'BuGn', 'YlGn',
              'PiYG', 'PRGn', 'RdBu', 'RdPu', 'RdYlBu', 'RdYlGn', 'PiYG',
              'PRGn', 'BrBG', 'PuOr', 'RdGy', 'RdBu', 'RdYlBu', 'RdYlGn',
              'Spectral', 'bwr','brg', 'seismic', 'pink', 'spring', 'summer',
              'autumn', 'winter', 'afmhot', 'copper', 'red', 'green', 'blue',
              'magenta', 'yellow', 'cyan', 'red_heat', 'green_heat',
              'blue_heat', 'ocean', 'terrain', 'jet', 'stdgamma', 'Accent',
              'Spectral', 'ocean', 'terrain', 'gnuplot', 'gnuplot2',
              'CMRmap', 'cubehelix', 'rainbow'):
    if cname in _cmaps and cname not in ColorMaps:
        ColorMaps[cname] = _cmaps[cname]
    rname = f'{cname}_r'
    if rname in _cmaps and rname not in ColorMaps:
        ColorMaps[rname] = _cmaps[rname]

# curated list of default of colormap names (not including '_r')
ColorMap_List = ['gray', 'coolwarm', 'viridis', 'cividis',
                 'inferno', 'plasma', 'magma', 'berlin',
                 'managua', 'vanimo', 'turbo', 'hot', 'cool', 'bone',
                 'Blues', 'Reds', 'blue_white', 'red_white']

Contrast_Levels = ('0', '0.00010', '0.00015', '0.00020', '0.0003', '0.0005',
                   '0.0007', '0.0010', '0.0015', '0.0020', '0.003', '0.005',
                   '0.007', '0.010', '0.015', '0.020', '0.03', '0.05', '0.07',
                   '0.10', '0.15', '0.20', '0.3', '0.5', '0.7', '1.0', '1.5',
                   '2.0', '3.0', '5.0', '7.0', '10.0', '15.0', '20.0', '30.0')

Interp_List = ('nearest', 'bicubic', 'quadric', 'gaussian', 'kaiser',
               'bessel', 'mitchell', 'catrom', 'spline16', 'spline36',
               'bilinear', 'hanning', 'hamming', 'hermite', 'sinc', 'lanczos')

Slices_List = ('None', 'X', 'Y')

RGB_COLORS = ('red', 'green', 'blue')

labstyle = wx.ALIGN_LEFT|wx.ALIGN_CENTER_VERTICAL|wx.ALL


def relative_luminance(r: float, g: float, b: float) -> float:
    """Calculate WCAG relative luminance for r,g,b values (on [0, 1]]"""
    def lin(col: float) -> float:
        if col <= 0.04045:
            return col / 12.92
        return ((col + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(r1, g1, b1, r2, g2, b2) -> float:
    """Return the WCAG contrast ratio between two hex colors."""
    lumin1 = relative_luminance(r1, g1, b1)
    lumin2 = relative_luminance(r2, g2, b2)
    lighter = max(lumin1, lumin2)
    darker = min(lumin1, lumin2)
    return (lighter + 0.05) / (darker + 0.05)

def contrasting_color(r, g, b):
    """
    return contrasting r,g,b color
    Note: values ranging from 0 to 1
    """
    if r > 2 or g > 2 or b > 2:
        r = r/255.0
        g = g/255.0
        b = b/255.0
    h, s, v = rgb_to_hsv(r, g, b)
    best_wcag, r0, b0, g0 = 0, 0, 0, 0
    for voff in np.linspace(0.97, 0.02, 12):
        for hoff in np.linspace(0.97, 0.02, 12):
            r2, g2, b2 = hsv_to_rgb((h+hoff)%1.0, s, (v+voff)%1.0)
            wcag = contrast_ratio(r, g, b, r2, g2, b2)
            diff = abs(r-r2)+abs(b-b2)+abs(b-b2)
            if wcag > best_wcag:
                best_wcag = wcag
                r0, g0, b0 = r2, g2, b2
            if best_wcag > 6.0:
                break
        if best_wcag > 6.0:
            break
    return r0, b0, g0

class ImageConfig:
    def __init__(self, axes=None, fig=None, canvas=None):
        self.axes   = axes
        self.fig  = fig
        self.canvas  = canvas
        gray =  ColorMaps['gray']
        self.cmap  = [gray]*3
        self.cmap_reverse = False
        self.interp = 'nearest'
        self.show_axis = False
        self.show_grid = False
        self.grid_color = '#807030'
        self.grid_alpha = 0.5
        self.log_scale = False
        self.flip_ud = False
        self.flip_lr = False
        self.rot_level  = 0
        self.contrast_level = 0
        self.datalimits = [None, None, None, None]
        self.cmap_lo = [0, 0, 0]
        self.cmap_range = 5000
        self.cmap_hi = [5000, 5000, 5000]
        self.tricolor_bg = 'black'
        self.tricolor_mode = 'rgb'
        self.int_lo = [0, 0, 0]
        self.int_hi = [1, 1, 1]
        self.data = None
        self.xdata = None
        self.ydata = None
        self.xlab = 'X'
        self.ylab = 'Y'
        self.indices = None
        self.title = 'image'
        self.style = 'image'
        self.overlays = []
        self.overlines = []
        self.ncontour_levels = 10
        self.contour_levels = None
        self.contour_labels = True
        self.cursor_mode = 'zoom'
        self.zoombrush = wx.Brush('#040410',  wx.SOLID)
        self.zoompen   = wx.Pen('#101090',  3, wx.SOLID)
        self.zoom_choices = ('both x and y', 'x only', 'y only')
        self.zoom_style = 'both'
        self.zoom_lims = []
        self.slices = Slices_List[0]
        self.slice_xy = -1, -1
        self.slice_width = 1
        self.slice_onmotion = False
        self.scalebar_show = False
        self.scalebar_showlabel = False
        self.scalebar_label = ''
        self.scalebar_textoffset =  10, 25
        self.scalebar_pos =  5, 5
        self.scalebar_size = 1, 1
        self.scalebar_pixelsize = None, None
        self.scalebar_units = 'mm'
        self.scalebar_color = '#EEEE99'
        self.text_fontsize = 10
        self._xfmt = None
        self._yfmt = None
        self.set_formatters()

    def set_colormap(self, name, reverse=False, icol=0):
        self.cmap_reverse = reverse
        if reverse and not name.endswith('_r'):
            name = name + '_r'
        elif not reverse and name.endswith('_r'):
            name = name[:-2]
        self.cmap[icol] = curr_cmap = ColorMaps.get(name, ColorMaps['gray'])
        if not hasattr(curr_cmap, '_lut'):
            try:
                curr_cmap._init()
            except:
                pass

        if hasattr(self, 'contour'):
            xname = 'gray'
            if name == 'gray_r':
                xname = 'Reds_r'
            elif name == 'gray':
                xname = 'Reds'
            elif name.endswith('_r'):
                xname = 'gray_r'
            self.contour.set_cmap(ColorMaps[xname])
        if hasattr(self, 'image'):
            self.image.set_cmap(curr_cmap)

        if hasattr(self, 'overlays') and hasattr(curr_cmap, '_lut'):
            for patch, mask, text, color in self.overlays:
                col = self.get_overlay_color(mask, curr_cmap,
                                               color=color)
                patch.set(edgecolor=col)
                text.set(color=col)

                for w in patch.labelTexts:
                    w.set_color(col)
                try:
                    for w in patch.collections:
                        w.set_edgecolor(col)
                except AttributeError:
                    pass

    def update_overlay(self, index, label=None, color=None, xtext=None,
                           ytext=None, auto_color=False, fontsize=None):
        """update label, color, and text posiition of overlayed area,
        by `index`.

        Use auto_color=True to use an automatically-set color.
        """
        patch, mask, text, ocolor = self.overlays[index]
        x, y = text.get_position()
        if xtext is None:
            xtext = x
        if ytext is None:
            ytext = y

        text.set_position((xtext, ytext))

        if label is not None:
            text.set_text(label)
        if fontsize is None:
            fontsize = self.text_fontsize
        text.set_fontsize(fontsize)

        if color is None:
            color = ocolor
        if auto_color:
            color = None
        color = self.get_overlay_color(mask, self.cmap[0], color=color)
        text.set_color(color)
        if hasattr(patch, 'collections'):
            for w in patch.collections:
                w.set_edgecolor(color)
        patch.set_edgecolor(color)
        self.overlays[index] = (patch, mask, text,  color)
        self.canvas.draw()
        return color


    def update_overline(self, index, label=None, color=None, x0=None, y0=None,
                        x1=None, y1=None, xpos=None, ypos=None,
                        linewidth=None, fontsize=None):
        """update label, color, endpoints, and width of overlay line by `index`"""
        ldat = self.overlines[index]
        for key, val in (('x0', x0), ('y0', y0), ('x1', x1), ('y1', y1),
                         ('color', color), ('linewidth', linewidth)):
            if val is not None:
                ldat[key] = val
        line = ldat['line']
        line.set_data([ldat['x0'], ldat['x1']], [ldat['y0'], ldat['y1']])
        line.set_color(ldat['color'])
        line.set_linewidth(ldat['linewidth'])

        if label is not None:
            ldat['label'] = label
        text = ldat['text']
        if text is None and ldat['label']:
            text = ldat['text'] = line.axes.text(
                (ldat['x0']+ldat['x1'])/2.0, (ldat['y0']+ldat['y1'])/2.0,
                ldat['label'], color=ldat['color'], size=self.text_fontsize)
        if text is not None:
            _xp, _yp = text.get_position()
            if xpos is None:
               xpos = _xp
            if ypos is None:
                ypos = _yp
            text.set_position((xpos, ypos))
            if fontsize is None:
                fontsize = self.text_fontsize
            text.set_fontsize(fontsize)
            text.set_text(ldat['label'] or '')
            text.set_color(ldat['color'])
            if fontsize is not None:
                text.set_fontsize(fontsize)
        self.canvas.draw()

    def delete_overline(self, index):
        """remove overlay line by `index`"""
        ldat = self.overlines.pop(index)
        for key in ('line', 'text'):
            if ldat.get(key) is not None:
                try:
                    ldat[key].remove()
                except (ValueError, NotImplementedError):
                    pass
        self.canvas.draw()

    def get_overlay_color(self, mask, cmap, color=None):
        """get color for overlayed area to provide decent contrast
        with data.

        """
        if color is not None:
            return color
        r, g, b = [210, 190, 50]
        if self.data is not None:
            drange = np.ptp(self.data) + 1.e-6
            if len(self.data.shape) == 3 and len(mask.shape) == 2:
                mask = mask.reshape(mask.shape[0], mask.shape[1], 1)

            dmask = np.where(abs(mask * self.data) > (drange*1.e-6))
            if len(dmask[0]) < 1:
                dcolor = cmap(self.data.mean()/drange)
            else:
                dcolor = cmap(self.data[dmask].mean()/drange)
            r, g, b = contrasting_color(dcolor[0], dcolor[1], dcolor[2])
            r, g, b = int(r*255), int(b*255), int(g*255)
        return f'#{r:02x}{g:02x}{b:02x}'


    def flip_vert(self):
        "flip image along vertical axis (up/down)"
        self.data = np.flipud(self.data)
        if self.ydata is not None:
            self.ydata = self.ydata[::-1]
        self.flip_ud = not self.flip_ud

    def flip_horiz(self):
        "flip image along horizontal axis (left/right)"
        self.data = np.fliplr(self.data)
        if self.xdata is not None:
            self.xdata = self.xdata[::-1]
        self.flip_lr = not self.flip_lr

    def rotate90(self, event=None):
        "rotate 90 degrees, CW"
        if self.xdata is not None:
            self.xdata = self.xdata[::-1]
        if self.ydata is not None:
            self.ydata = self.ydata[:]
        self.xdata, self.ydata = self.ydata, self.xdata
        self.xlab, self.ylab = self.ylab, self.xlab
        self.data = np.rot90(self.data)
        self.rot_level += 1
        if self.rot_level == 4:
            self.rot_level = 0

    def reset_formats(self):
        "reset formats for x/y axis"
        self._xfmt = self._yfmt = None

    def set_formatters(self):
        if self.axes is not None:
            self.axes.xaxis.set_major_formatter(FuncFormatter(self.xformatter))
            self.axes.yaxis.set_major_formatter(FuncFormatter(self.yformatter))

    def xformatter(self, x, pos):
        " x-axis formatter "
        return self._format(x, pos, dtype='x')

    def yformatter(self, y, pos):
        " y-axis formatter "
        return self._format(y, pos, dtype='y')

    def set_format_str(self, axis, dat):
        try:
            ticks = axis.get_major_locator()()
        except:
            ticks = [0, 1]

        dticks = []
        for t in ticks:
            try:
                dticks.append(dat[int(t)])
            except:
                pass
        if len(dticks) < 2:
            dticks.append(dat.min())
            dticks.append(dat.max())
        dticks = np.array(dticks)
        dstep = max(2.e-15, abs(np.diff(dticks).mean()))
        if dstep > 5e4 or (dstep < 5.e-4 and dticks.mean() < 5.e-2):
            fmt = '%.2e'
        else:
            ndigs = max(0, 3 - round(log10(dstep)))
            while ndigs >= 0:
                if np.abs(dticks- np.round(dticks, decimals=ndigs)).max() < 2e-3*dstep:
                    ndigs -= 1
                else:
                    break
            fmt = '%%1.%df' % min(9, ndigs+1)
        return fmt

    def _format(self, x, pos, dtype='x'):
        """ home built tick formatter to use with FuncFormatter():
        x     value to be formatted
        type  'x' or 'y' or 'y2' to set which list of ticks to get

        also sets self._yfmt/self._xfmt for statusbar
        """
        if dtype == 'y':
            ax = self.axes.yaxis
            dat  = self.ydata
            if dat is None:
                dat = np.arange(self.data.shape[0])
            if self._yfmt is None:
                self._yfmt = self.set_format_str(ax, dat)
            fmt = self._yfmt

        else:
            ax = self.axes.xaxis
            dat = self.xdata
            if dat is None:
                dat = np.arange(self.data.shape[1])
            if self._xfmt is None:
                self._xfmt = self.set_format_str(ax, dat)
            fmt = self._xfmt

        try:
            s =  fmt % dat[int(x)]
        except:
            s = ''
        s.strip()
        s = s.replace('+', '')
        while s.find('e0')>0:
            s = s.replace('e0','e')
        while s.find('-0')>0:
            s = s.replace('-0','-')
        return s

    def relabel(self):
        " re draw labels (title, x,y labels)"
        pass

    def set_zoombrush(self,color, style):
        self.zoombrush = wx.Brush(color, style)

    def set_zoompen(self,color, style):
        self.zoompen = wx.Pen(color, 3, style)

    def tricolor_white_bg(self, img):
        """transforms image from RGB with (0,0,0)
        showing black to  RGB with 0,0,0 showing white

        takes the Red intensity and sets
        the new intensity to go
        from (0, 0.5, 0.5) (for Red=0)  to (0, 0, 0) (for Red=1)
        and so on for the Green and Blue maps.

        Thus the image will be transformed from
          old intensity                new intensity
          (0.0, 0.0, 0.0) (black)   (1.0, 1.0, 1.0) (white)
          (1.0, 1.0, 1.0) (white)   (0.0, 0.0, 0.0) (black)
          (1.0, 0.0, 0.0) (red)     (1.0, 0.5, 0.5) (red)
          (0.0, 1.0, 0.0) (green)   (0.5, 1.0, 0.5) (green)
          (0.0, 0.0, 1.0) (blue)    (0.5, 0.5, 1.0) (blue)

        """
        tmp = 0.5*(1.0 - (img - img.min())/(img.max() - img.min()))
        out = tmp*0.0
        out[:,:,0] = tmp[:,:,1] + tmp[:,:,2]
        out[:,:,1] = tmp[:,:,0] + tmp[:,:,2]
        out[:,:,2] = tmp[:,:,0] + tmp[:,:,1]
        return out

    def rgb2cmy(self, img, whitebg=False):
        """transforms image from RGB to CMY"""
        tmp = img*1.0
        if whitebg:
            tmp = (1.0 - (img - img.min())/(img.max() - img.min()))
        out = tmp*0.0
        out[:,:,0] = (tmp[:,:,1] + tmp[:,:,2])/2.0
        out[:,:,1] = (tmp[:,:,0] + tmp[:,:,2])/2.0
        out[:,:,2] = (tmp[:,:,0] + tmp[:,:,1])/2.0
        return out

    def set_config(self, interp=None, colormap=None, reverse_colormap=None,
                   contrast_level=0, flip_ud=None, flip_lr=None,
                   rot=None, tricolor_bg=None, ncontour_levels=None,
                   title=None, style=None):
        """set configuration options:

           interp, colormap, reverse_colormap, contrast_level, flip_ud,
           flip_lr, rot, tricolor_bg, ncontour_levels, title, style
        """
        if interp is not None:
            interp = interp.lower()
            self.interp = interp if interp in Interp_List else self.interp

        if colormap is not None:
            colormap = colormap.lower()
            if colormap.endswith('_r'):
                reverse_colormap = True
                colormap = colormap[:-2]
            self.colormap = colormap if colormap in ColorMaps else self.colormap

        if contrast_level is not None:
            self.contrast_level = float(contrast_level)

        self.cmap_reverse = bool(ifnot_none(reverse_colormap, self.cmap_reverse))
        self.flip_ud = bool(ifnot_none(flip_ud, self.flip_ud))
        self.flip_lr = bool(ifnot_none(flip_lr, self.flip_lr))
        self.rot     = bool(ifnot_none(rot, self.rot))

        if tricolor_bg is not None:
            tricolor_bg = tricolor_bg.lower()
            if tricolor_bg in ('black', 'white'):
                self.tricolor_bg = tricolor_bg

        if ncontour_levels is not None:
            self.ncontour_level = int(ncontour_levels)

        if style is not None:
            style = style.lower()
            if style in ('image', 'contour'):
                self.style = style

        self.title = ifnot_none(title, self.title)


    def get_config(self):
        """get dictionary of configuration options"""
        out = {'reverse_colormap': self.cmap_reverse}
        for attr in ('interp', 'colormap', 'contrast_level', 'flip_ud',
                     'flip_lr', 'rot', 'tricolor_bg', 'ncontour_levels',
                     'title', 'style'):
            out[attr] = getattr(self, attr)
        return out

class ImageConfigFrame(wx.Frame):
    """ GUI Configure Frame for Images"""
    def __init__(self, parent=None, config=None, trace_color_callback=None):
        if config is None:
            config = ImageConfig()
        self.conf   = config
        self.parent = parent
        self.canvas = self.conf.canvas
        self.axes = self.canvas.figure.get_axes()
        self.DrawPanel()
        mbar = wx.MenuBar()
        fmenu = wx.Menu()
        MenuItem(self, fmenu, "Save Configuration\tCtrl+S",
                 "Save Configuration",
                 self.save_config)
        MenuItem(self, fmenu, "Load Configuration\tCtrl+R",
                 "Load Configuration",
                 self.load_config)
        mbar.Append(fmenu, 'File')
        self.SetMenuBar(mbar)

    def save_config(self, evt=None, fname='wxmplot.yaml'):
        file_choices = 'YAML Config File (*.yaml)|*.yaml'
        dlg = wx.FileDialog(self, message='Save image configuration',
                            defaultDir=get_cwd(),
                            defaultFile=fname,
                            wildcard=file_choices,
                            style=wx.FD_SAVE|wx.FD_CHANGE_DIR)

        if dlg.ShowModal() == wx.ID_OK:
            conf = self.conf.get_current_config()
            ppath = os.path.abspath(dlg.GetPath())
            with open(ppath, 'w', encoding='utf-8') as fh:
                fh.write("%s\n" % yaml.dump(conf))


    def load_config(self, evt=None):
        file_choices = 'YAML Config File (*.yaml)|*.yaml'
        dlg = wx.FileDialog(self, message='Read image configuration',
                            defaultDir=get_cwd(),
                            wildcard=file_choices,
                            style=wx.FD_OPEN)

        if dlg.ShowModal() == wx.ID_OK:
            conf = yaml.safe_load(open(os.path.abspath(dlg.GetPath()), 'r').read())
            self.conf.load_config(conf)

    def begin_subpanel(self, parent, font=None):
        panel = scrolled.ScrolledPanel(parent, size=(550, 450),
                                       style=wx.GROW|wx.TAB_TRAVERSAL, name='p1')
        if font is None:
            font = wx.Font(12, wx.SWISS, wx.NORMAL, wx.NORMAL, False)

        panel.SetFont(font)
        sizer = wx.GridBagSizer(2, 2)
        return panel, sizer

    def finish_subpanel(self, panel, sizer):
        autopack(panel, sizer)
        panel.SetupScrolling()
        return panel


    def make_contour_panel(self, parent, font=None):
        panel, sizer = self.begin_subpanel(parent, font=font)

        # contours
        label = SimpleText(panel,  "# Levels:")

        self.ncontours = FloatSpin(panel, value=self.conf.ncontour_levels,
                                   min_val=0, max_val=5000,
                                   increment=1, digits=0, size=(60, -1),
                                   action=self.onContourEvents)

        self.showlabels = Check(panel, label='Show Contour Labels?',
                                default=self.conf.contour_labels,
                                action=self.onContourEvents)

        irow = 0
        sizer.Add(label,           (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.ncontours,  (irow, 1), (1, 1), labstyle, 2)
        irow += 1
        sizer.Add(self.showlabels, (irow, 0), (1, 2), labstyle, 2)

        return self.finish_subpanel(panel, sizer)


    def make_grid_panel(self, parent, font=None):
        panel, sizer = self.begin_subpanel(parent, font=font)

        # Grid
        label_gcolor = SimpleText(panel, "Color:")
        label_galpha = SimpleText(panel, "Alpha:")
        self.show_grid = Check(panel, label='Show Grid with Labeled Axes?',
                               default=self.conf.show_grid,
                               action=self.onGridEvents)

        self.grid_alpha = FloatSpin(panel, value=self.conf.grid_alpha,
                                    min_val=0, max_val=1,
                                    increment=0.05, digits=3, size=(130, -1),
                                    action=self.onGridEvents)

        self.grid_color = csel.ColourSelect(panel,  -1, "",
                                            mpl_color(self.conf.grid_color),
                                            size=(50, -1))
        self.grid_color.Bind(csel.EVT_COLOURSELECT, self.onGridEvents)

        irow = 0
        sizer.Add(self.show_grid, (irow, 0), (1, 2), labstyle, 2)
        irow += 1
        sizer.Add(label_gcolor,     (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.grid_color,  (irow, 1), (1, 1), labstyle, 2)
        irow += 1
        sizer.Add(label_galpha,     (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.grid_alpha,  (irow, 1), (1, 1), labstyle, 2)

        return self.finish_subpanel(panel, sizer)

    def make_colormap_panel(self, parent, font=None):
        panel, sizer = self.begin_subpanel(parent, font=font)

        label = SimpleText(panel, "ColorMaps:")
        cmap_apply = Button(panel, 'Apply', size=(125, -1),
                                    action=self.onColorMaps)

        self.cmap_view = cview = dv.DataViewListCtrl(panel, style=DVSTYLE)
        cview.SetMinSize((400, 450))
        cview.AppendToggleColumn(' Use ', width=75, mode=dv.DATAVIEW_CELL_ACTIVATABLE)
        cview.AppendTextColumn(' Color Map ', width=175)
        for col in range(2):
            this = cview.Columns[col]
            this.Sortable = True
            this.Alignment = this.Renderer.Alignment = wx.ALIGN_LEFT

        self.cmap_view.DeleteAllItems()
        for name in ColorMaps:
            if not name.endswith('_r'):
                self.cmap_view.AppendItem((name in ColorMap_List, name))

        irow = 0
        sizer.Add(label, (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(cmap_apply, (irow, 1), (1, 1), labstyle, 2)
        irow += 1
        sizer.Add(self.cmap_view, (irow, 0), (5, 3), labstyle, 2)

        return self.finish_subpanel(panel, sizer)


    def make_overlay_shapes_panel(self, parent, font=None):
        panel, sizer = self.begin_subpanel(parent, font=font)

        edit_label = SimpleText(panel, "Edit Selected Area:")
        text_label = SimpleText(panel, "Label:")
        col_label = SimpleText(panel, "Color:")
        xpos_label = SimpleText(panel, "XPos:")
        ypos_label = SimpleText(panel, "YPos:")
        fsize_label = SimpleText(panel, "Font Size:")

        col_auto = Button(panel, 'Auto-Select Color', size=(175, -1),
                            action=self.onOverlayAutoColor)
        self.ov_label = TextCtrl(panel, '', size=(200, -1),
                                 action=self.onOverlayValue)

        copy_col = Button(panel, 'Copy Color to Selected', size=(175, -1),
                            action=self.onCopyColor)
        copy_fsize = Button(panel, 'Copy FontSize to Selected', size=(175, -1),
                            action=self.onCopyFontSize)

        sel_all  = Button(panel, 'Select All',  size=(150, -1), action=self.onSelAll)
        sel_none = Button(panel, 'Select None', size=(150, -1), action=self.onSelNone)
        if self.conf.data is not None:
            ymax, xmax = self.conf.data.shape[0], self.conf.data.shape[1]
        else:
            xmax = ymax = 50000
        self.ov_xpos = FloatSpin(panel, value=1,
                                 min_val=0, max_val=xmax+1,
                                 increment=1, digits=0, size=(80, -1),
                                 action=self.onOverlayValue)
        self.ov_ypos = FloatSpin(panel, value=1,
                                 min_val=0, max_val=ymax+1,
                                 increment=1, digits=0, size=(80, -1),
                                 action=self.onOverlayValue)
        self.ov_fsize = FloatSpin(panel, value=self.conf.text_fontsize,
                                 min_val=0, max_val=60, increment=1,
                                 digits=0, action=self.onOverlayValue)

        self.ov_color = csel.ColourSelect(panel, -1, "", '#EEEEEE', size=(80, -1))
        self.ov_color.Bind(csel.EVT_COLOURSELECT, self.onOverlayColor)

        self.ov_selected = {}

        self.ov_view = hview = dv.DataViewListCtrl(panel, style=DVSTYLE)
        hview.SetMinSize((550, 200))
        hview.AppendTextColumn('#', width=30)
        hview.AppendTextColumn('Label ', width=125)
        hview.AppendTextColumn('X Position', width=65)
        hview.AppendTextColumn('Y Position ', width=65)
        hview.AppendTextColumn('Color ', width=90)
        hview.AppendToggleColumn('Select', width=50)
        for col in range(6):
            this = hview.Columns[col]
            this.Alignment = this.Renderer.Alignment = wx.ALIGN_LEFT

        hview.Bind(dv.EVT_DATAVIEW_SELECTION_CHANGED, self.onOverlaySelect)
        self.fill_overlay_view()

        irow = 0
        sizer.Add(SimpleText(panel, 'Overlayed Areas'),
                  (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(sel_all,  (irow, 2), (1, 2), labstyle, 2)
        sizer.Add(sel_none,  (irow, 4), (1, 2), labstyle, 2)

        irow += 1
        sizer.Add(hview,   (irow, 0), (5, 7), labstyle, 2)
        irow += 5
        sizer.Add(edit_label,      (irow, 0), (1, 4), labstyle, 2)
        irow += 1
        sizer.Add(text_label,     (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.ov_label,  (irow, 1), (1, 3), labstyle, 2)
        sizer.Add(fsize_label,    (irow, 4), (1, 1), labstyle, 2)
        sizer.Add(self.ov_fsize,   (irow, 5), (1, 1), labstyle, 2)

        irow += 1
        sizer.Add(xpos_label,     (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.ov_xpos,   (irow, 1), (1, 1), labstyle, 2)
        sizer.Add(ypos_label,     (irow, 2), (1, 1), labstyle, 2)
        sizer.Add(self.ov_ypos,   (irow, 3), (1, 1), labstyle, 2)
        sizer.Add(copy_fsize,     (irow, 4), (1, 2), labstyle, 2)
        irow += 1
        sizer.Add(col_label,       (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.ov_color,   (irow, 1), (1, 1), labstyle, 2)
        sizer.Add(col_auto,        (irow, 2), (1, 2), labstyle, 2)
        sizer.Add(copy_col,        (irow, 4), (1, 2), labstyle, 2)

        return self.finish_subpanel(panel, sizer)


    def make_overlay_lines_panel(self, parent, font=None):
        # overlay lines
        panel, sizer = self.begin_subpanel(parent, font=font)

        if self.conf.data is not None:
            ymax, xmax = self.conf.data.shape[0], self.conf.data.shape[1]
        else:
            xmax = ymax = 50000

        xpos_label = SimpleText(panel, "XPos:")
        ypos_label = SimpleText(panel, "YPos:")
        fsize_label = SimpleText(panel, "Font Size:")
        self.ol_xpos = FloatSpin(panel, value=1,
                                 min_val=0, max_val=xmax+1,
                                 increment=1, digits=0, size=(80, -1),
                                 action=self.onOverlineValue)
        self.ol_ypos = FloatSpin(panel, value=1,
                                 min_val=0, max_val=ymax+1,
                                 increment=1, digits=0, size=(80, -1),
                                 action=self.onOverlineValue)

        self.ol_fsize = FloatSpin(panel, value=self.conf.text_fontsize,
                                  min_val=0, max_val=60, increment=1,
                                  digits=0, action=self.onOverlineValue)

        col_auto = Button(panel, 'Auto-Select Color', size=(175, -1),
                            action=self.onOverlineAutoColor)

        self.ol_view = lview = dv.DataViewListCtrl(panel, style=DVSTYLE)
        lview.SetMinSize((550, 120))
        lview.AppendTextColumn('#', width=30)
        lview.AppendTextColumn('Label ', width=125)
        for name in ('X0', 'Y0', 'X1', 'Y1'):
            lview.AppendTextColumn(name, width=55)
        lview.AppendTextColumn('Color ', width=80)
        lview.AppendTextColumn('Width ', width=50)


        for col in range(8):
            this = lview.Columns[col]
            this.Alignment = this.Renderer.Alignment = wx.ALIGN_LEFT
        lview.Bind(dv.EVT_DATAVIEW_SELECTION_CHANGED, self.onOverlineSelect)

        self.ol_label = TextCtrl(panel, '', size=(200, -1),
                                 action=self.onOverlineValue)
        self.ol_pts = []
        for i in range(4):
            maxv = xmax if i in (0, 2) else ymax
            self.ol_pts.append(FloatSpin(panel, value=0, min_val=0,
                                         max_val=maxv+1, increment=1, digits=1,
                                         size=(80, -1),
                                         action=self.onOverlineValue))
        self.ol_width = FloatSpin(panel, value=1, min_val=0.5, max_val=20,
                                  increment=0.5, digits=1, size=(80, -1),
                                  action=self.onOverlineValue)
        self.ol_color = csel.ColourSelect(panel, -1, "", '#EEEEEE',
                                          size=(80, -1))
        self.ol_color.Bind(csel.EVT_COLOURSELECT, self.onOverlineColor)
#         ol_del = Button(panel, 'Delete Selected Line', size=(175, -1),
#                         action=self.onOverlineDelete)
        self.fill_overline_view()

        irow = 0
        sizer.Add(SimpleText(panel, 'Overlayed Lines'),
                  (irow, 0), (1, 2), labstyle, 2)
        irow += 1
        sizer.Add(lview, (irow, 0), (3, 7), labstyle, 2)
        irow += 3
        sizer.Add(SimpleText(panel, 'Edit Selected Line:'),
                  (irow, 0), (1, 2), labstyle, 2)
        irow += 1
        sizer.Add(SimpleText(panel, "Label:"), (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.ol_label,  (irow, 1), (1, 3), labstyle, 2)
        sizer.Add(fsize_label,    (irow, 4), (1, 1), labstyle, 2)
        sizer.Add(self.ol_fsize,   (irow, 5), (1, 1), labstyle, 2)


        irow += 1
        sizer.Add(xpos_label,     (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.ol_xpos,   (irow, 1), (1, 1), labstyle, 2)
        sizer.Add(ypos_label,     (irow, 2), (1, 1), labstyle, 2)
        sizer.Add(self.ol_ypos,   (irow, 3), (1, 1), labstyle, 2)


        irow += 1
        sizer.Add(SimpleText(panel, "Color:"), (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.ol_color,  (irow, 1), (1, 1), labstyle, 2)
        sizer.Add(col_auto,       (irow, 2), (1, 2), labstyle, 2)

        irow += 1
        sizer.Add(SimpleText(panel, "Line Coordinates:"), (irow, 0), (1, 2), labstyle, 2)
        sizer.Add(SimpleText(panel, "Line Width:"), (irow, 3), (1, 1), labstyle, 2)
        sizer.Add(self.ol_width,  (irow, 4), (1, 1), labstyle, 2)

        irow += 1
        sizer.Add(SimpleText(panel, "X0:"), (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.ol_pts[0],           (irow, 1), (1, 1), labstyle, 2)
        sizer.Add(SimpleText(panel, "Y0:"), (irow, 2), (1, 1), labstyle, 2)
        sizer.Add(self.ol_pts[1],           (irow, 3), (1, 1), labstyle, 2)
        irow += 1
        sizer.Add(SimpleText(panel, "X1:"), (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.ol_pts[2], (irow, 1), (1, 1), labstyle, 2)
        sizer.Add(SimpleText(panel, "Y1:"), (irow, 2), (1, 1), labstyle, 2)
        sizer.Add(self.ol_pts[3], (irow, 3), (1, 1), labstyle, 2)

        # sizer.Add(ol_del,         (irow, 2), (1, 3), labstyle, 2)

        return self.finish_subpanel(panel, sizer)

    def fill_overline_view(self, event=None):
        """(re)populate overlay line view from config"""
        self.ol_view.DeleteAllItems()
        for i, ld in enumerate(self.conf.overlines):
            self.ol_view.AppendItem((str(i+1), ld['label'] or '',
                                     f"{ld['x0']:.1f}", f"{ld['y0']:.1f}",
                                     f"{ld['x1']:.1f}", f"{ld['y1']:.1f}",
                                     str(ld['color']), f"{ld['linewidth']:.1f}"))

    def onOverlineSelect(self, event=None):
        row = self.ol_view.GetSelectedRow()
        if row == wx.NOT_FOUND or row >= len(self.conf.overlines):
            return
        ld = self.conf.overlines[row]
        ltext = ld['text']
        xpos, ypos = [int(i) for i in ltext.get_position()]
        self.ol_xpos.SetValue(xpos or 1)
        self.ol_ypos.SetValue(ypos or 1)
        self.ol_fsize.SetValue(ltext.get_fontsize())

        self.ol_label.SetValue(ld['label'] or '')
        for spin, key in zip(self.ol_pts, ('x0', 'y0', 'x1', 'y1')):
            spin.SetValue(ld[key])
        self.ol_width.SetValue(ld['linewidth'])
        self.ol_color.SetColour(ld['color'])

    def onOverlineValue(self, event=None):
        row = self.ol_view.GetSelectedRow()
        if row == wx.NOT_FOUND or row >= len(self.conf.overlines):
            return
        x0, y0, x1, y1 = [p.GetValue() for p in self.ol_pts]
        xpos, ypos, fsize = [p.GetValue() for p in (self.ol_xpos, self.ol_ypos, self.ol_fsize)]
        self.conf.update_overline(row, label=self.ol_label.GetValue(),
                                  x0=x0, y0=y0, x1=x1, y1=y1,
                                  xpos=xpos, ypos=ypos, fontsize=fsize,
                                  linewidth=self.ol_width.GetValue())
        self.fill_overline_view()
        self.ol_view.SelectRow(row)

    def onOverlineColor(self, event=None):
        row = self.ol_view.GetSelectedRow()
        if row == wx.NOT_FOUND or row >= len(self.conf.overlines):
            return
        color = hexcolor(self.ol_color.GetValue()[:3])
        self.conf.update_overline(row, color=color)
        self.ol_view.SetTextValue(color, row, 6)

    def onOverlineDelete(self, event=None):
        row = self.ol_view.GetSelectedRow()
        if row == wx.NOT_FOUND or row >= len(self.conf.overlines):
            return
        self.conf.delete_overline(row)
        self.fill_overline_view()

    def fill_overlay_view(self, event=None):
        """(re)populate overlay area view from config"""
        self.ov_view.DeleteAllItems()
        for i, h in enumerate(self.conf.overlays):
            patch, mask, ltext, color = h
            if color is None:
                color = self.conf.update_overlay(i, auto_color=True)
            label = ltext.get_text()
            sel =  self.ov_selected.get(i+1, False)
            xpos, ypos = [str(int(i)) for i in ltext.get_position()]
            self.ov_view.AppendItem((str(i+1), label, xpos, ypos, str(color), sel))

    def onOverlayValue(self, event=None):
        row = self.ov_view.GetSelectedRow()
        if row == wx.NOT_FOUND or row >= len(self.conf.overlays):
            return

        label = self.ov_label.GetValue()
        xpos  = self.ov_xpos.GetValue()
        ypos  = self.ov_ypos.GetValue()
        fsize = self.ov_fsize.GetValue()

        self.ov_view.SetTextValue(label, row, 1)
        self.ov_view.SetTextValue(str(int(xpos)), row, 2)
        self.ov_view.SetTextValue(str(int(ypos)), row, 3)

        self.conf.update_overlay(row, label=label,
                                     xtext=xpos, ytext=ypos, fontsize=fsize)


    def onOverlaySelect(self, event=None):
        row = self.ov_view.GetSelectedRow()
        if row == wx.NOT_FOUND or row >= len(self.conf.overlays):
            return

        ha = self.conf.overlays[row]
        fontsize = ha[2].get_fontsize()

        label = self.ov_view.GetTextValue(row, 1)
        xpos  = self.ov_view.GetTextValue(row, 2)
        ypos  = self.ov_view.GetTextValue(row, 3)
        color = self.ov_view.GetTextValue(row, 4)
        self.ov_label.SetValue(label)
        self.ov_xpos.SetValue(int(xpos))
        self.ov_ypos.SetValue(int(ypos))
        self.ov_fsize.SetValue(int(fontsize))
        if color != 'auto':
            self.ov_color.SetValue(color)

    def onSelAll(self, event=None):
        for row in range(self.ov_view.GetItemCount()):
            self.ov_view.SetValue(True, row, 5)
            self.ov_selected.get(row+1, True)

    def onSelNone(self, event=None):
        for row in range(self.ov_view.GetItemCount()):
            self.ov_view.SetValue(False, row, 5)
            self.ov_selected.get(row+1, False)

    def onCopyColor(self, event=None):
        color = hexcolor(self.ov_color.GetValue()[:3])
        for row in range(self.ov_view.GetItemCount()):
            if self.ov_view.GetValue(row, 5):
                self.conf.update_overlay(row, color=color)
                self.ov_view.SetTextValue(color, row, 4)

    def onCopyFontSize(self, event=None):
        fsize = self.ov_fsize.GetValue()
        for row in range(self.ov_view.GetItemCount()):
            if self.ov_view.GetValue(row, 5):
                self.conf.update_overlay(row, fontsize=fsize)


    def onOverlayColor(self, event=None):
        row = self.ov_view.GetSelectedRow()
        if row == wx.NOT_FOUND or row >= len(self.conf.overlays):
            return
        color = hexcolor(self.ov_color.GetValue()[:3])
        self.conf.update_overlay(row, color=color)
        self.ov_view.SetTextValue(color, row, 4)
        self.ov_view.SelectRow(row)

    def onOverlayAutoColor(self, event=None):
        row = self.ov_view.GetSelectedRow()
        if row == wx.NOT_FOUND or row >= len(self.conf.overlays):
            return
        color = self.conf.update_overlay(row, auto_color=True)
        self.ov_view.SetTextValue(color, row, 4)
        self.ov_view.SelectRow(row)
        self.ov_color.SetColour(color)

    def onOverlineAutoColor(self, event=None):
        row = self.ol_view.GetSelectedRow()
        ld = self.conf.overlines[row]
        ny, nx = self.conf.data.shape

        x0 = max(0,  ld['x0'] - 1)
        x1 = min(nx, ld['x1'] + 1)
        y0 = max(0,  ld['y0'] - 1)
        y1 = min(ny, ld['y1'] + 1)
        mask = np.zeros((ny, nx), dtype=np.int8)
        mask[y0:y1, x0:x1] = 1
        color = self.conf.get_overlay_color(mask, self.conf.cmap[0], color=None)

        self.conf.update_overline(row, color=color)
        self.ol_view.SetTextValue(color, row, 6)
        self.ol_view.SelectRow(row)
        self.ol_color.SetColour(color)

    def make_slice_panel(self, parent, font=None):
        panel, sizer = self.begin_subpanel(parent, font=font)

        # X/Y Slices

        label_dir = SimpleText(panel, "Direction:")
        label_wid = SimpleText(panel, "Width (pixels):")
        self.slice_width = FloatSpin(panel, value=self.conf.slice_width,
                                     min_val=0, max_val=5000,
                                     increment=1, digits=0, size=(60, -1),
                                     action=self.onSliceEvents)
        self.slice_dir =  Choice(panel, size=(90, -1),
                                 choices=Slices_List,
                                 action=self.onSliceEvents)
        self.slice_dir.SetStringSelection(self.conf.slices)

        self.slice_dynamic = Check(panel,label='Slices Follow Mouse Motion?',
                                   default=self.conf.slice_onmotion,
                                   action=self.onSliceEvents)
        irow = 0
        sizer.Add(self.slice_dynamic, (irow, 0), (1, 2), labstyle, 2)
        irow += 1
        sizer.Add(label_dir,        (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.slice_dir,   (irow, 1), (1, 1), labstyle, 2)
        irow += 1
        sizer.Add(label_wid,        (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.slice_width, (irow, 1), (1, 1), labstyle, 2)

        return self.finish_subpanel(panel, sizer)

    def make_scalebar_panel(self, parent, font=None):
        panel, sizer = self.begin_subpanel(parent, font=font)

        # Scalebar
        conf = self.conf
        ypos, xpos = conf.scalebar_pos
        tyoff, txoff = conf.scalebar_textoffset
        ysiz, xsiz = conf.scalebar_size
        units = conf.scalebar_units
        dshape = conf.data.shape
        ystep, xstep = conf.scalebar_pixelsize
        if xstep is None or ystep is None:
            ystep, xstep = 1, 1
            if conf.xdata is not None:
                xstep = abs(np.diff(self.conf.xdata).mean())
            if conf.ydata is not None:
                ystep = abs(np.diff(self.conf.ydata).mean())
            conf.scalebar_pixelsize = ystep, xstep


        lab_opts = {'size': (120, -1)}
        color_label = SimpleText(panel, 'Color: ')
        xpos_label = SimpleText(panel, 'X Position: ')
        ypos_label = SimpleText(panel, 'Y Position: ')
        size_label = SimpleText(panel, 'Scalebar Size: ')
        pos_label = SimpleText(panel, 'Scalebar Position (pixels from lower left):')
        toff_label = SimpleText(panel, 'Label Position (pixels from scalebar):')
        xoff_label = SimpleText(panel, 'X Offset: ')
        yoff_label = SimpleText(panel, 'Y Offset: ')

        width_label = SimpleText(panel, 'Width (%s): ' % units)
        self.width_label = width_label
        height_label = SimpleText(panel, 'Height (pixels): ')
        pixsize_label = SimpleText(panel, 'Pixel Size: ')
        xpix_label = SimpleText(panel, 'X pixelsize: ')
        ypix_label = SimpleText(panel, 'Y pixelsize: ')


        self.pixunits = LabeledTextCtrl(panel, value=self.conf.scalebar_units,
                                        size=(80, -1),
                                        labeltext=' Units:',
                                        action=self.onScalebarEvents)

        self.show_scalebar = Check(panel, label='Show Scalebar',
                                   default=self.conf.scalebar_show,
                                   action=self.onScalebarEvents)

        self.show_label = Check(panel, label='Show Label?',
                                default=self.conf.scalebar_showlabel,
                                action=self.onScalebarEvents)


        stext = "Image Size: X=%d, Y=%d pixels" % (dshape[1], dshape[0])

        scale_text = SimpleText(panel, label=stext)

        self.label  = LabeledTextCtrl(panel, value=self.conf.scalebar_label,
                                      size=(150, -1),
                                      labeltext='Label:',
                                      action=self.onScalebarEvents)


        self.color = csel.ColourSelect(panel,  -1, "",
                                       mpl_color(self.conf.scalebar_color),
                                       size=(50, -1))
        self.color.Bind(csel.EVT_COLOURSELECT, self.onScalebarEvents)



        opts = dict(increment=1, digits=0, size=(100, -1),
                    action=self.onScalebarEvents)

        self.xpos = FloatSpin(panel,  value=xpos, max_val=dshape[1],
                              min_val=0, **opts)
        self.ypos = FloatSpin(panel,  value=ypos, max_val=dshape[0],
                              min_val=0, **opts)

        self.txoff = FloatSpin(panel,  value=txoff, max_val=dshape[1],
                               min_val=-dshape[1], **opts)
        self.tyoff = FloatSpin(panel,  value=tyoff, max_val=dshape[0],
                               min_val=-dshape[0], **opts)

        self.t_fsize = FloatSpin(panel, value=self.conf.text_fontsize,
                                 min_val=0, max_val=60,  **opts)

        opts['increment'] = 0.5
        opts['digits'] = 1
        self.height = FloatSpin(panel, value=ysiz, max_val=dshape[0],
                                min_val=0, **opts)


        opts['increment'] = xstep
        opts['digits'] = max(1, 2 - int(np.log10(abs(xstep))))
        self.width = FloatSpin(panel, value=xsiz, max_val=dshape[1]*xstep, **opts)

        opts['increment'] = 0.001
        opts['digits'] = 5
        self.xpix = FloatSpin(panel, value=xstep, **opts)
        self.ypix = FloatSpin(panel, value=ystep, **opts)


        irow = 0
        sizer.Add(scale_text,      (irow, 0), (1, 4), labstyle, 2)

        irow += 1
        sizer.Add(self.show_scalebar,  (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(color_label,     (irow, 2), (1, 1), labstyle, 2)
        sizer.Add(self.color,      (irow, 3), (1, 1), labstyle, 2)

        irow += 1
        sizer.Add(pixsize_label,       (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.pixunits.label, (irow, 1), (1, 1), labstyle, 2)
        sizer.Add(self.pixunits,       (irow, 2), (1, 1), labstyle, 2)

        irow += 1
        sizer.Add(xpix_label,      (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.xpix,       (irow, 1), (1, 1), labstyle, 2)
        sizer.Add(ypix_label,      (irow, 2), (1, 1), labstyle, 2)
        sizer.Add(self.ypix,       (irow, 3), (1, 1), labstyle, 2)

        irow += 1
        sizer.Add(HLine(panel, size=(500, -1)), (irow, 0), (1, 4), labstyle, 2)

        irow += 1
        sizer.Add(size_label,       (irow, 0), (1, 3), labstyle, 2)

        irow += 1
        sizer.Add(width_label,     (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.width,      (irow, 1), (1, 1), labstyle, 2)
        sizer.Add(height_label,    (irow, 2), (1, 1), labstyle, 2)
        sizer.Add(self.height,     (irow, 3), (1, 1), labstyle, 2)


        irow += 1
        sizer.Add(pos_label,     (irow, 0), (1, 3), labstyle, 2)

        irow += 1
        sizer.Add(xpos_label,   (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.xpos,    (irow, 1), (1, 1), labstyle, 2)
        sizer.Add(ypos_label,   (irow, 2), (1, 1), labstyle, 2)
        sizer.Add(self.ypos,    (irow, 3), (1, 1), labstyle, 2)

        irow += 1
        sizer.Add(HLine(panel, size=(500, -1)), (irow, 0), (1, 4), labstyle, 2)

        irow += 1
        sizer.Add(self.show_label,  (irow, 0), (1, 1), labstyle, 2)
        irow += 1
        sizer.Add(self.label.label, (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.label,       (irow, 1), (1, 3), labstyle, 2)

        irow += 1
        sizer.Add(SimpleText(panel, 'Font Size:'), (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.t_fsize,         (irow, 1), (1, 3), labstyle, 2)


        irow += 1
        sizer.Add(toff_label,   (irow, 0), (1, 3), labstyle, 2)

        irow += 1
        sizer.Add(xoff_label,   (irow, 0), (1, 1), labstyle, 2)
        sizer.Add(self.txoff,   (irow, 1), (1, 1), labstyle, 2)
        sizer.Add(yoff_label,   (irow, 2), (1, 1), labstyle, 2)
        sizer.Add(self.tyoff,   (irow, 3), (1, 1), labstyle, 2)


        return self.finish_subpanel(panel, sizer)

    def DrawPanel(self):
        style = wx.DEFAULT_FRAME_STYLE
        wx.Frame.__init__(self, self.parent, -1, 'Configure Image', style=style)

        font = wx.Font(12, wx.SWISS, wx.NORMAL, wx.NORMAL, False)
        self.SetFont(font)

        self.nb = flatnotebook(self, with_nav_buttons=True, with_smart_tabs=True)
        self.nb.AddPage(self.make_scalebar_panel(parent=self.nb, font=font),
                        'Scalebar', True)
        self.nb.AddPage(self.make_grid_panel(parent=self.nb, font=font),
                        'Grid Overlay', True)

        self.nb.AddPage(self.make_slice_panel(parent=self.nb, font=font),
                        'X/Y Slices', True)

        self.nb.AddPage(self.make_colormap_panel(parent=self.nb, font=font),
                        'Color Maps', True)

        self.nb.AddPage(self.make_contour_panel(parent=self.nb, font=font),
                        'Contours', True)
        self.nb.AddPage(self.make_overlay_shapes_panel(parent=self.nb, font=font),
                        'Overlay Shapes', True)
        self.nb.AddPage(self.make_overlay_lines_panel(parent=self.nb, font=font),
                        'Overlay Lines', True)
        self.nb.SetSelection(0)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.nb, 1, wx.GROW|wx.ALIGN_LEFT|wx.LEFT|wx.TOP|wx.BOTTOM|wx.EXPAND, 3)
        autopack(self, sizer)

        self.SetMinSize((500, 350))
        xsiz, ysiz = self.GetBestSize()
        self.SetSize((25*(1 + int(xsiz/25)), 25*(2 + int(ysiz/25))))
        self.Show()
        self.Raise()

    def onColorMaps(self, event=None):
        selected = []
        for row in range(self.cmap_view.GetItemCount()):
            sel = self.cmap_view.GetValue(row, 0)
            name = self.cmap_view.GetValue(row, 1)
            if sel:
                selected.append(name)

        global ColorMap_List
        ColorMap_List = selected
        if len(self.parent.cmap_panels) == 1:
            cmap_choice = self.parent.cmap_panels[0].cmap_choice
            cmap_choice.Clear()
            cmap_choice.AppendItems(selected)

    def onGridEvents(self, event=None):
        self.conf.show_grid = self.show_grid.IsChecked()
        self.conf.grid_color = hexcolor(self.grid_color.GetValue()[:3])
        self.conf.grid_alpha = self.grid_alpha.GetValue()
        self.parent.panel.autoset_margins()
        self.parent.panel.redraw()

    def onContourEvents(self, event=None):
        self.conf.ncontour_levels = self.ncontours.GetValue()
        self.conf.contour_labels  = self.showlabels.IsChecked()
        self.parent.onContourToggle()

    def onSliceEvents(self, event=None):
        self.conf.slice_width = self.slice_width.GetValue()
        self.conf.slices = self.slice_dir.GetStringSelection()
        self.conf.slice_onmotion = self.slice_dynamic.IsChecked()
        self.parent.onSliceChoice()

    def onScalebarEvents(self, event=None):
        self.conf.scalebar_show = self.show_scalebar.IsChecked()
        self.conf.scalebar_showlabel = self.show_label.IsChecked()
        self.conf.scalebar_label = self.label.GetValue()
        self.conf.scalebar_pos =  self.ypos.GetValue(), self.xpos.GetValue()
        self.conf.scalebar_textoffset =  self.tyoff.GetValue(), self.txoff.GetValue()
        self.conf.scalebar_size = self.height.GetValue(), self.width.GetValue()

        self.conf.scalebar_color = col = hexcolor(self.color.GetValue()[:3])
        self.conf.scalebar_units  = self.pixunits.GetValue()

        self.width_label.SetLabel('Width (%s): ' % self.conf.scalebar_units)

        self.conf.scalebar_pixelsize =  self.ypix.GetValue(), self.xpix.GetValue()

        self.conf.text_fontsize = self.t_fsize.GetValue()
        self.parent.panel.redraw()
