// SPDX-License-Identifier: MIT
// Keep the D3DX9 math headers separate from the Direct3D 7 types.
#include <d3dx9math.h>
#include <stdio.h>
#include <string.h>

int test_math(void)
{
    D3DXMATRIX m, inv, singular;
    D3DXVECTOR3 point = {1, 3, -2}, moved, back;
    memset(&singular, 0, sizeof(singular));
    if (D3DXMatrixInverse(&inv, NULL, &singular) != NULL ||
        D3DXMatrixTranslation(&m, 7, -2, 3) != &m ||
        D3DXVec3TransformCoord(&moved, &point, &m) != &moved ||
        moved.x != 8 || moved.y != 1 || moved.z != 1 ||
        D3DXMatrixInverse(&inv, NULL, &m) != &inv ||
        D3DXVec3TransformCoord(&back, &moved, &inv) != &back ||
        back.x != point.x || back.y != point.y || back.z != point.z)
        return 0;
    puts("D3DX9_43 translation and inverse passed, singular rejected");
    return 1;
}
