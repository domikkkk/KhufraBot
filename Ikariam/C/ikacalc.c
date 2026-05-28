#include "Islands.h"
#include "garrison.h"
#include <Python.h>
#include <structmember.h>

/* =========================
   ISLAND OBJECT (SCALAR)
   ========================= */

typedef struct {
    PyObject_HEAD
    island isl;
} IslandObject;

static PyObject* Island_new(PyTypeObject *type, PyObject *args, PyObject *kwds)
{
    IslandObject *self = (IslandObject*)type->tp_alloc(type, 0);
    return (PyObject*)self;
}

static int Island_init(IslandObject *self, PyObject *args, PyObject *kwds)
{
    int x, y;
    if (!PyArg_ParseTuple(args, "ii", &x, &y))
        return -1;

    self->isl.x = x;
    self->isl.y = y;
    return 0;
}

static PyObject* Island_repr(PyObject *self)
{
    IslandObject *o = (IslandObject*)self;
    return PyUnicode_FromFormat("Island(x=%d, y=%d)", o->isl.x, o->isl.y);
}

static PyTypeObject IslandType = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "ikacalc.Island",
    .tp_basicsize = sizeof(IslandObject),
    .tp_flags = Py_TPFLAGS_DEFAULT,
    .tp_new = Island_new,
    .tp_init = (initproc)Island_init,
    .tp_repr = Island_repr,
};


/* =========================
   BOOSTER OBJECT (SCALAR)
   ========================= */

typedef struct {
    PyObject_HEAD
    booster boost;
} BoosterObject;

static PyObject* Booster_new(PyTypeObject *type, PyObject *args, PyObject *kwds)
{
    BoosterObject *self = (BoosterObject*)type->tp_alloc(type, 0);
    if (!self)
        return NULL;

    self->boost.d = 0;
    self->boost.c = 0;
    self->boost.time = 0.0f;

    return (PyObject*)self;
}

static int Booster_init(BoosterObject *self, PyObject *args, PyObject *kwds)
{
    int d, c;
    float time;

    if (!PyArg_ParseTuple(args, "iif", &d, &c, &time))
        return -1;

    self->boost.d = d;
    self->boost.c = c;
    self->boost.time = time;

    return 0;
}

static PyObject* Booster_repr(PyObject *self)
{
    BoosterObject *o = (BoosterObject*)self;

    return PyUnicode_FromFormat(
        "Booster(d=%d, c=%d, time=%f)",
        o->boost.d,
        o->boost.c,
        o->boost.time
    );
}


static PyTypeObject BoosterType = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "ikacalc.Booster",
    .tp_basicsize = sizeof(BoosterObject),
    .tp_flags = Py_TPFLAGS_DEFAULT,

    .tp_new = Booster_new,
    .tp_init = (initproc)Booster_init,
    .tp_repr = Booster_repr,
};


/* =========================
   TIME OBJECT (SCALAR)
   ========================= */

typedef struct {
    PyObject_HEAD
    Time time;
} TimeObject;

static PyObject* Time_new(PyTypeObject *type, PyObject *args, PyObject *kwds)
{
    TimeObject *self = (TimeObject*)type->tp_alloc(type, 0);
    return (PyObject*)self;
}

static int Time_init(TimeObject *self, PyObject *args, PyObject *kwds)
{
    int d, h, m, s;
    if (!PyArg_ParseTuple(args, "iiii", &d, &h, &m, &s))
        return -1;

    self->time.d = d;
    self->time.h = h;
    self->time.m = m;
    self->time.s = s;
    return 0;
}

static PyObject* Time_repr(PyObject *self)
{
    TimeObject *o = (TimeObject*)self;
    return PyUnicode_FromFormat("Time(days=%d, hours=%d, minutes=%d, seconds=%d)", o->time.d, o->time.h, o->time.m, o->time.s);
}

static PyTypeObject TimeType = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "ikacalc.Time",
    .tp_basicsize = sizeof(TimeObject),
    .tp_flags = Py_TPFLAGS_DEFAULT,
    .tp_new = Time_new,
    .tp_init = (initproc)Time_init,
    .tp_repr = Time_repr,
};

/* =========================
   GENERIC ARRAY (NUMPY-LIKE)
   ========================= */

typedef struct {
    PyObject_HEAD
    PyObject *array;
    Py_ssize_t i;
} ArrayIter;


typedef struct {
    PyObject_HEAD

    void *data;
    Py_ssize_t size;
    Py_ssize_t itemsize;
    const char *format;

    int owner;   // czy mamy free()
} GenericArrayObject;


static PyObject* Generic_iter(PyObject *self)
{
    GenericArrayObject *arr = (GenericArrayObject*)self;

    PyObject *list = PyList_New(arr->size);

    for (Py_ssize_t i = 0; i < arr->size; i++) {
        void *ptr = (char*)arr->data + i * arr->itemsize;

        PyObject *item;

        if (arr->itemsize == sizeof(booster)) {
            booster *b = (booster*)ptr;
            item = Py_BuildValue("iif", b->d, b->c, b->time);
        }
        else if (arr->itemsize == sizeof(island)) {
            island *is = (island*)ptr;
            item = Py_BuildValue("ii", is->x, is->y);
        }
        else {
            PyErr_SetString(PyExc_TypeError, "unknown struct");
            return NULL;
        }

        PyList_SET_ITEM(list, i, item);
    }

    return PyObject_GetIter(list);
}

/* BUFFER */

static int Generic_getbuffer(PyObject *obj, Py_buffer *view, int flags)
{
    GenericArrayObject *self = (GenericArrayObject*)obj;

    view->obj = obj;
    Py_INCREF(obj);

    view->buf = self->data;
    view->len = self->size * self->itemsize;

    view->readonly = 1;
    view->itemsize = self->itemsize;
    view->ndim = 1;

    view->format = self->format;

    static Py_ssize_t shape;
    shape = self->size;

    static Py_ssize_t stride;
    stride = self->itemsize;

    view->shape = &shape;
    view->strides = &stride;

    view->suboffsets = NULL;
    view->internal = NULL;

    return 0;
}

static void Generic_releasebuffer(PyObject *obj, Py_buffer *view)
{
    Py_DECREF(obj);
}

static PyBufferProcs Generic_buffer = {
    .bf_getbuffer = Generic_getbuffer,
    .bf_releasebuffer = Generic_releasebuffer
};


/* DEALLOC */

static void Generic_dealloc(PyObject *self)
{
    GenericArrayObject *o = (GenericArrayObject*)self;

    if (o->owner && o->data)
        free(o->data);

    Py_TYPE(self)->tp_free(self);
}


/* TYPE */

static PyTypeObject GenericArrayType = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "ikacalc.Array",
    .tp_basicsize = sizeof(GenericArrayObject),
    .tp_flags = Py_TPFLAGS_DEFAULT,
    .tp_as_buffer = &Generic_buffer,
    .tp_dealloc = Generic_dealloc,
    .tp_iter = Generic_iter,
};


/* =========================
   WRAPPER (CORE IDEA)
   ========================= */

static PyObject* wrap_array(void *data, Py_ssize_t n, size_t itemsize, const char *format)
{
    GenericArrayObject *obj =
        PyObject_New(GenericArrayObject, &GenericArrayType);

    obj->data = data;
    obj->size = n;
    obj->itemsize = itemsize;
    obj->format = format;
    obj->owner = 1;

    return (PyObject*)obj;
}


/* =========================
   FUNCTIONS
   ========================= */

static PyObject* py_distance(PyObject *self, PyObject *args)
{
    PyObject *a_obj, *b_obj;

    PyArg_ParseTuple(args, "OO", &a_obj, &b_obj);

    IslandObject *a = (IslandObject*)a_obj;
    IslandObject *b = (IslandObject*)b_obj;

    float d = distance(&a->isl, &b->isl);

    return PyFloat_FromDouble(d);
}


/* GET TIMES -> BOOSTERS ARRAY */
static PyObject* py_get_times(PyObject *self, PyObject *args)
{
    PyObject *a_obj, *b_obj;

    PyArg_ParseTuple(args, "OO", &a_obj, &b_obj);

    island *a = &((IslandObject*)a_obj)->isl;
    island *b = &((IslandObject*)b_obj)->isl;

    List l = get_times(a, b);

    return wrap_array(
        l.p,
        l.n,
        sizeof(booster),
        "iif"
    );
}


/* GET TIME -> FLOAT */
static PyObject* py_get_time(PyObject *self, PyObject *args, PyObject* kwargs)
{
    PyObject *a_obj, *b_obj;
    int d = 0, t = 0, c = 0;

    static char *kwlist[] = {"a", "b", "d", "t", "c", NULL};

    if (!PyArg_ParseTupleAndKeywords(args, kwargs, "OO|iii", kwlist, &a_obj, &b_obj, &d, &t, &c))
        return NULL;
    
    if (!PyObject_TypeCheck(a_obj, &IslandType) ||
        !PyObject_TypeCheck(b_obj, &IslandType)) {
        PyErr_SetString(PyExc_TypeError, "Expected Island");
        return NULL;
    }

    island *a = &((IslandObject*)a_obj)->isl;
    island *b = &((IslandObject*)b_obj)->isl;

    float time = get_time(a, b, d, t, c);

    return PyFloat_FromDouble(time);
}


/* FIND -> ISLAND ARRAY */
static PyObject* py_find(PyObject *self, PyObject *args)
{
    PyObject *isl_obj;
    float time;

    if (!PyArg_ParseTuple(args, "Of", &isl_obj, &time))
        return NULL;

    IslandObject *isl = (IslandObject*)isl_obj;

    List l = find(&isl->isl, time);

    return wrap_array(
        l.p,
        l.n,
        sizeof(island),
        "ii"
    );
}


/* garrison -> int */
static PyObject* py_garrison(PyObject *self, PyObject *args)
{
    int a;
    int b_val;
    PyObject *b_obj = NULL;

    if (!PyArg_ParseTuple(args, "i|O", &a, &b_obj))
        return NULL;

    int *b_ptr = NULL;

    if (b_obj && b_obj != Py_None) {
        b_val = (int)PyLong_AsLong(b_obj);
        b_ptr = &b_val;
    }

    int ret = garrison(&a, b_ptr);

    return PyLong_FromLong(ret);
}


/* GET TIME FROM FLOAT -> TIME */
static PyObject* py_get_time_from_float(PyObject *self, PyObject *args)
{
    float time;

    if (!PyArg_ParseTuple(args, "f", &time))
        return NULL;

    Time t = get_time_from_float(time);

    TimeObject *obj = PyObject_New(TimeObject, &TimeType);
    obj->time = t;
    return (PyObject*)obj;
}


/* =========================
   MODULE
   ========================= */

static PyMethodDef Methods[] = {
    {"distance", py_distance, METH_VARARGS, ""},
    {"get_times", py_get_times, METH_VARARGS, ""},
    {"get_time", (PyCFunction)py_get_time, METH_VARARGS | METH_KEYWORDS, ""},
    {"find", py_find, METH_VARARGS, ""},
    {"garrison", py_garrison, METH_VARARGS, ""},
    {"get_time_from_float", py_get_time_from_float, METH_VARARGS, ""},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    "ikacalc",
    NULL,
    -1,
    Methods
};

PyMODINIT_FUNC PyInit_ikacalc(void)
{
    PyObject *m = PyModule_Create(&module);

    PyType_Ready(&IslandType);
    PyType_Ready(&BoosterType);
    PyType_Ready(&GenericArrayType);
    PyType_Ready(&TimeType);

    Py_INCREF(&IslandType);
    PyModule_AddObject(m, "Island", (PyObject*)&IslandType);

    Py_INCREF(&BoosterType);
    PyModule_AddObject(m, "Booster", (PyObject*)&BoosterType);

    Py_INCREF(&GenericArrayType);
    PyModule_AddObject(m, "Array", (PyObject*)&GenericArrayType);

    Py_INCREF(&TimeType);
    PyModule_AddObject(m, "Time", (PyObject*)&TimeType);

    return m;
}
