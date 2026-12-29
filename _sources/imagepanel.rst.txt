==========================================================
:class:`ImagePanel`
==========================================================

.. module:: imagepanel

The :class:`ImagePanel` class supports image display, including gray-scale
and false-color maps or contour plots for 2-D arrays of intensity.
:class:`ImagePanel` is derived from a :class:`wx.Panel` and so can be
easily included in a wxPython GUI application.

While the image can be customized programmatically, the only interactivity
built in to the :class:`ImagePanel` itself is the ability to zoom in and
out.  In contrast, an :class:`ImageFrame` provides many more ways to
manipulate the displayed image, as will be discussed below.

.. class:: ImagePanel(parent, size=(525, 450), dpi=100, messenger=None, **kws)

   Create an Image Panel, a :class:`wx.Panel`

   :param parent: wx parent object.
   :param size:   figure size in pixel.
   :param dpi:    dots per inch for figure.
   :param messenger: function for accepting output messages.
   :type messenger: callable or ``None``

   The *size*, and *dpi* arguments are sent to matplotlib's
   :class:`Figure`.  The *messenger* should should be a function that
   accepts text messages from the panel for informational display.  The
   default value is to use :func:`sys.stdout.write`.

   Extra keyword parameters are sent to the wx.Panel.

   The configuration settings for an image (its colormap, smoothing,
   orientation, and so on) are controlled through configuration
   attributes.


.. _imageconfig:

Image Configuration Window
-----------------------------


.. image:: images/ImageConfig.png
   :width: 75 %


.. image:: images/ImageConfig_CMaps.png
   :width: 75 %


Most of options for working with images and contour maps can be found from
the main window or menu selections, but some options need more specialized
configurations that can be accessed from the Image Configuration Window
([Ctrl-K]).  Here, the user can select the number of levels for contour
plots, and whether the contour line will show intensity values.  For the
X/Y slices, the user can select which slice is shown and also whether the
slice shown sums over more than one pixel across the dimension chosen which
can be useful for smoothing out noisy images.

There are several options for configuring a scalebar to show on the image.
The user can set the pixel size in the units of their choice, and then set
the size of the scalebar in those units.  The position and color of the
scalebar and the text label to go below the scalebar can be set.  The
example shown above asserts that the pixel size is 0.1 mm, and will create
a 1 mm scalebar in the lower left of the image, as shown below:


.. image:: images/imshow_scalebar.png
   :width: 95 %

.. _imageconfig_overlays:

Configuring Overlays
-----------------------------

Overlay shapes can be added with `ImagePanel.add_overlay()` and
Overlay lines can be added with  `ImagePanel.add_overlay_line()` can
be configured by users with the "Overlays" tab from the configuration
window.

.. image:: images/ImageConfig_overlays.png
   :width: 75 %

.. image:: images/ImageConfig_overlines.png
   :width: 75 %

The Image Configuration panels to configure overlay shapes and overlay
lines are shown above From these window, the user can change the
colors and text, font size, and placement of labels for overlays.
Overlayed lines are listed in a separate table below the overlayed
areas, where the label, color, line width, and end points of each line
can be changed, and where a line can be deleted.


:class:`ImagePanel` methods
===================================

.. method:: display(data, x=None, y=None, style='image', **kws)

   display a new image from the 2-D numpy array *data*.  If provided, the
   *x* and *y* values will be used as coordinates for the pixels for
   display purposes.


.. method:: clear()

  clear the image

.. method:: update_image(data)

  update the image with new data.  This can be significantly faster than
  re-displaying the data.

.. method:: redraw()

  redraw the image, as when the configuration attributes have been
  changed.

.. method:: add_overlay(form='blob', x0=None, y0=None, x1=None, y1=None, mask=None, label=None, color=None, xpos=None, ypos=None, fontsize=None)

  add a labeled overlay to the image.  Coordinates are in pixels of the
  image array.

  :param form:  one of  ``'point'``, ``'rectangle'``, ``'circle'``, ``'ellipse'``, ``'blob'``, or ``'line'``.
  :param x0:    first x value (center x for ``'circle'`` and ``'ellipse'``).
  :param y0:    first y value (center y for ``'circle'`` and ``'ellipse'``).
  :param x1:    second x value (diameter for ``'circle'``, horizontal axis length for ``'ellipse'``).
  :param y1:    second y value (vertical axis length for ``'ellipse'``).
  :param mask:  2-D array, the same shape as the image, that is non-zero in the area to outline.  Required for ``form='blob'``.
  :param label: text label for the overlay.
  :param color: color for the overlay outline and label.  If ``None``, a color is chosen to contrast with the image.
  :param xpos:  x position of the label.
  :param ypos:  y position of the label.
  :param fontsize: font size for the label.

  For ``form='line'``, this calls :meth:`add_overlay_line`.  All other forms
  outline an area, as with :meth:`add_overlay_area`, and are kept in the
  list ``conf.overlays``.

.. method:: add_overlay_area(mask, label=None, color=None, icol=0, use_label_index=False, xpos=None, ypos=None, xoff=0, yoff=0, fontsize=None)

  add an overlay that outlines an arbitrarily shaped area, given by the
  boolean or integer array *mask*, which must have the same shape as the
  image.  The label is placed at the center of the area unless *xpos* and
  *ypos* are given, and can be shifted with *xoff* and *yoff*.

.. method:: add_overlay_line(x0, y0, x1, y1, label=None, color=None, linewidth=1, linestyle='solid', xpos=None, ypos=None, fontsize=None)

  add a line overlay from (*x0*, *y0*) to (*x1*, *y1*), in pixel
  coordinates.  Returns the index of the new line.

  :param label:     text label.  No label is drawn if ``None``.
  :param color:     color for the line and label (default ``'#E5E5E5'``).
  :param linewidth: line width.
  :param linestyle: any matplotlib line style.
  :param xpos:      x position of the label (default: middle of the line).
  :param ypos:      y position of the label (default: middle of the line).
  :param fontsize:  font size for the label.

  Added lines are kept in the list ``conf.overlines``, as dictionaries with
  keys ``'line'``, ``'text'``, ``'x0'``, ``'y0'``, ``'x1'``, ``'y1'``,
  ``'label'``, ``'color'``, ``'linewidth'``, and ``'linestyle'``.  A line can
  be modified with ``conf.update_overline(index, ...)`` and removed with
  ``conf.delete_overline(index)``.

.. method:: clear_overlays()

  remove all overlays from the image, both areas and lines.

.. method:: clear_overlay_lines()

  remove only the overlay lines from the image.


:class:`ImagePanel` callback attributes
=========================================

An :class:`ImagePanel` instance has several **callback** attributes that can be used to get information from the
image panel.


.. data:: data_callback

     A function that is called with the data and `x` and `y` values each time :meth:`display` is called.

.. data:: lasso_callback

     A function that is called with the data and selected points when the cursor is in **lasso mode** and a new set of points has been selected.

.. data:: cursor_callback

     A function that is called with the `x` and `y` position clicked on each left-button event.

.. data:: contour_callback

     A function that is called with the contour levels each time :meth:`display` is called with ``style='contour'``.


:class:`ImageFrame`:  A wx.Frame for Image Display
==========================================================

.. module:: imageframe

In addition to providing a top-level window frame holding an
:class:`ImagePanel`, an :class:`ImageFrame` provides the end-user with many ways to
manipulate the image:

   1. display x, y, intensity coordinates (left-click)
   2. zoom in on a particular region of the plot (left-drag).
   3. change color maps.
   4. flip and rotate image.
   5. select optional smoothing interpolation.
   6. modify intensity scales.
   7. save high-quality plot images (as PNGs), copy to system clipboard, or print.
   8. export data arrays to ASCII text file or TIFF files.

These options are all available programmatically as well, by setting the
configuration attributes and redrawing the image.


.. class:: ImageFrame(parent, size=(550, 450), **kws)

   Create an Image Frame, a :class:`wx.Frame`.  This is a Frame with an
   :class:`ImagePanel` and several menus and controls for changing the color table and
   smoothing options as well as switching the display style between "image" and "contour".


Image configuration with :class:`ImageConfig`
==============================================================

To change any of the attributes of the image on an :class:`ImagePanel`, you
can set the corresponding attribute of the panel's :attr:`conf`.   That is,
if you create an :class:`ImagePanel`, you can set the colormap with::

    import matplotlib.cm as cmap
    im_panel = ImagePanel(parent)
    im_panel.display(data_array)

    # now change colormap:
    im_panel.conf.cmap = cmap.cool
    im_panel.redraw()

    # now rotate the image by 90 degrees (clockwise):
    im_panel.conf.rot = True
    im_panel.redraw()

    # now flip the image (top/bottom), apply log-scaling,
    # and apply gaussian interpolation
    im_panel.conf.flip_ud = True
    im_panel.conf.log_scale = True
    im_panel.conf.interp = 'gaussian'
    im_panel.redraw()

For a :class:`ImageFrame`, you can access this attribute as *frame.panel.conf.cmap*.

The list of configuration attributes and their meaning are given in the
:ref:`Table of Image Configuration attributes <imageconf_table>`

.. _imageconf_table:

Table of Image Configuration attributes:  All of these are members of the
*panel.conf* object, as shown in the example above.

  +-----------------+------------+---------+---------------------------------------------+
  | attribute       |   type     | default | meaning                                     |
  +=================+============+=========+=============================================+
  | rot             | bool       | False   | rotate image 90 degrees clockwise           |
  +-----------------+------------+---------+---------------------------------------------+
  | flip_ud         | bool       | False   | flip image top/bottom                       |
  +-----------------+------------+---------+---------------------------------------------+
  | flip_lr         | bool       | False   | flip image left/right                       |
  +-----------------+------------+---------+---------------------------------------------+
  | log_scale       | bool       | False   | display log(image)                          |
  +-----------------+------------+---------+---------------------------------------------+
  | contrast_level  | float      | 0       | contrast level (percentage)                 |
  +-----------------+------------+---------+---------------------------------------------+
  | cmap            | colormap   | gray    | colormap for intensity scale                |
  +-----------------+------------+---------+---------------------------------------------+
  | cmap_reverse    | bool       | False   | reverse colormap                            |
  +-----------------+------------+---------+---------------------------------------------+
  | interp          | string     | nearest | interpolation, smoothing algorithm          |
  +-----------------+------------+---------+---------------------------------------------+
  | xylims          | list       | None    | xmin, xmax, ymin, ymax for display          |
  +-----------------+------------+---------+---------------------------------------------+
  | cmap_lo         | int        | 0       | low intensity percent for colormap mapping  |
  +-----------------+------------+---------+---------------------------------------------+
  | cmap_hi         | int        | 100     | high intensity percent for colormap mapping |
  +-----------------+------------+---------+---------------------------------------------+
  | int_lo          | float      | None    | low intensity when autoscaling is off       |
  +-----------------+------------+---------+---------------------------------------------+
  | int_hi          | float      | None    | high intensity when autoscaling is off      |
  +-----------------+------------+---------+---------------------------------------------+
  | style           | string     | 'image' | 'image' or 'contour'                        |
  +-----------------+------------+---------+---------------------------------------------+
  | ncontour_levels | int        | 10      | number of contour levels                    |
  +-----------------+------------+---------+---------------------------------------------+
  | contour_levels  | list       | None    | list of contour levels                      |
  +-----------------+------------+---------+---------------------------------------------+
  | contour_labels  | list       | None    | list of contour labels                      |
  +-----------------+------------+---------+---------------------------------------------+

Some notes:

1. *cmap* is an instance of a matplotlib colormap.
2. *cmap_lo* and *cmap_hi* set the low and high values for the sliders that compress the
   colormap, and are on a scale from 0 to 100.
3. In contrast, *int_lo* and *int_hi* set the map intensity
   values and so can be used to put two different maps on the
   same intensity intensity scale.
4. *contrast_level* can be used to automatically set the *int_lo* and
   *int_hi* values based on the distribution of intensities in the data.
