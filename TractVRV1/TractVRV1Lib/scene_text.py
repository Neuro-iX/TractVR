import vtk


def visibleTextCount(renderer):
    if renderer is None:
        return 0
    props = renderer.GetViewProps()
    props.InitTraversal()
    count = 0
    for _ in range(props.GetNumberOfItems()):
        prop = props.GetNextProp()
        if isinstance(prop, vtk.vtkTextActor3D) and prop.GetVisibility():
            count += 1
    return count
