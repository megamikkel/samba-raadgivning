"""Bankproduktagenten: produktregister (lsb.dk-øjebliksbillede) og produktforslag efter kortkontrakt v2."""
from .register import ProductRegister, RegisterError  # noqa: F401
from .agent import propose  # noqa: F401
