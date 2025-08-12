import marimo

__generated_with = "0.14.16"
app = marimo.App(width="full")


@app.cell
def _():
    import marimo as mo
    from image_fetcher import ImageFetcher
    import numpy as np
    import cv2
    from processing import extract_ycalibration, extract_data, find_frame_bbox, cut_frame_bbox, G2Y_VALUE, Y2R_VALUE
    from processing import extract_xcalibration
    import matplotlib.pyplot as plt
    import matplotlib
    import seaborn as sns

    matplotlib.rcParams['figure.figsize'] = [10, 5]
    return (
        ImageFetcher,
        cut_frame_bbox,
        cv2,
        extract_data,
        extract_xcalibration,
        extract_ycalibration,
        find_frame_bbox,
        plt,
    )


@app.cell
def _(ImageFetcher, cut_frame_bbox, cv2, find_frame_bbox, plt):
    fetcher = ImageFetcher()
    image = fetcher.fetch()

    def show_image(image: cv2.Mat):
        """Display an image using matplotlib."""
        bbox = find_frame_bbox(image)
        frame = cut_frame_bbox(image, bbox)
    
        plt.imshow(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        plt.show()
    
    return image, show_image


@app.cell
def _(image, show_image):
    show_image(image.image)
    return


@app.cell
def _(extract_data, image):
    data = extract_data(image.image)
    return (data,)


@app.cell
def _(data, extract_xcalibration, extract_ycalibration, image):
    ycalibration = extract_ycalibration(image)
    xcalibration = extract_xcalibration(image)
    data['x_calibrated'] = data['pixel_x'].apply(xcalibration.apply)
    data['y_calibrated'] = data['pixel_y'].apply(ycalibration.apply)
    return


app._unparsable_cell(
    r"""
    sns.lineplot(data[data['x_calibrated'], x='x_calibrated', y='y_calibrated', color='black')
    plt.semilogy()
    plt.axhspan(ymin=-1, ymax=G2Y_VALUE, color=\"green\", alpha=1)
    plt.axhspan(ymin=G2Y_VALUE, ymax=Y2R_VALUE, color=\"yellow\", alpha=1)
    plt.axhspan(ymin=Y2R_VALUE, ymax=1000, color=\"red\", alpha=1)
    plt.ylim([1,10])
    plt.show()
    """,
    name="_"
)


@app.cell
def _(image, show_image):
    show_image(image.image)
    return


if __name__ == "__main__":
    app.run()
