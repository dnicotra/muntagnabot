import marimo

__generated_with = "0.14.16"
app = marimo.App(width="full")


@app.cell
def _():
    import marimo as mo
    from main import get_image
    from main import find_frame_bbox
    from main import cut_frame_bbox
    from main import show_image
    import matplotlib.pyplot as plt
    from matplotlib import rcParams
    rcParams["figure.figsize"] = (10, 5)
    import cv2
    import numpy as np
    return (
        cut_frame_bbox,
        cv2,
        find_frame_bbox,
        get_image,
        mo,
        np,
        plt,
        show_image,
    )


@app.cell
def _(get_image, show_image):
    image = get_image()
    show_image(image)
    return (image,)


@app.cell
def _(cut_frame_bbox, find_frame_bbox, image, show_image):
    bbox = find_frame_bbox(image)
    cut_image = cut_frame_bbox(image, bbox)
    show_image(cut_image)
    return (cut_image,)


@app.cell
def _(cut_image, cv2, show_image):
    gray_image = cv2.cvtColor(cut_image, cv2.COLOR_BGR2GRAY)
    inverted_image = cv2.bitwise_not(gray_image)
    thresholded_image = cv2.threshold(inverted_image, 98, 255, cv2.THRESH_TOZERO)[1]
    show_image(thresholded_image)
    return (thresholded_image,)


@app.cell
def _(mo, thresholded_image):
    column_slider = mo.ui.slider(0, thresholded_image.shape[1] - 1, 1)
    column_slider
    return (column_slider,)


@app.cell
def _(column_slider, np, plt, thresholded_image):
    column = thresholded_image[:, column_slider.value]
    plt.plot(column, color="white", marker="o", markersize=1, linestyle="None")
    diff = np.abs(np.diff(column.astype(np.int64)))
    plt.plot(diff, color="red", marker="o", markersize=1, linestyle="None")
    plt.xlim([column.argmax()-20, column.argmax()+20])
    plt.show()
    return


@app.cell
def _(np, thresholded_image):
    x_list = []
    y_list = []
    for col_idx in range(thresholded_image.shape[1]):
        x_list.append(col_idx)
        col = thresholded_image[:, col_idx]
        if col[col > 0].size > 0:
            y_list.append(thresholded_image.shape[0] - np.argmax(np.abs(np.diff(col.astype(np.int64)))))
        else:
            y_list.append(np.nan)
    
    return x_list, y_list


@app.cell
def _(plt, x_list, y_list):
    plt.plot(x_list, y_list)
    return


@app.cell
def _(x_list):
    len(x_list)
    return


if __name__ == "__main__":
    app.run()
