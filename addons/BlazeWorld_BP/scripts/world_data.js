// Written by tools/make_blaze_world.py. Do not edit by hand.
export const WORLD = {
 "spawn": [
  0,
  36,
  19
 ],
 "town": {
  "center": [
   0,
   0
  ],
  "radius": 118
 },
 "lands": {
  "lava": {
   "center": [
    0,
    -262
   ],
   "gate": [
    0,
    -170
   ]
  },
  "mansion": {
   "center": [
    205,
    -205
   ],
   "gate": [
    205,
    -139
   ]
  },
  "ice": {
   "center": [
    268,
    0
   ],
   "gate": [
    196,
    0
   ]
  },
  "ocean": {
   "center": [
    200,
    205
   ],
   "gate": [
    200,
    93
   ]
  },
  "puzzle": {
   "center": [
    0,
    262
   ],
   "gate": [
    0,
    182
   ]
  },
  "desert": {
   "center": [
    -205,
    200
   ],
   "gate": [
    -205,
    130
   ]
  },
  "jungle": {
   "center": [
    -268,
    0
   ],
   "gate": [
    -192,
    0
   ]
  },
  "sky": {
   "center": [
    -205,
    -205
   ],
   "gate": [
    -205,
    -139
   ]
  }
 },
 "lavaRadius": 135,
 "places": {
  "town.plaza": [
   0,
   36,
   14
  ],
  "blaze_house.blaze_home": [
   25,
   36,
   -49
  ],
  "blaze_house.blaze_lab": [
   20,
   28,
   -61
  ],
  "ruby_house.ruby_home": [
   -25,
   36,
   -49
  ],
  "noob.noob": [
   26,
   36,
   13
  ],
  "pro.pro": [
   39,
   36,
   19
  ],
  "hacker.hacker": [
   56,
   36,
   26
  ],
  "god.god": [
   69,
   36,
   37
  ],
  "lucky.lucky": [
   -10,
   36,
   59
  ],
  "toy_store.toy_store": [
   50,
   36,
   -25
  ],
  "playground.playground": [
   25,
   36,
   49
  ],
  "bunker.bunker": [
   -62,
   21,
   24
  ],
  "arcade.arcade": [
   -47,
   36,
   -24
  ],
  "lava.castle_gate": [
   0,
   36,
   -228
  ],
  "lava.throne": [
   0,
   36,
   -266
  ],
  "volcano.volcano_door": [
   -64,
   36,
   -270
  ],
  "volcano.volcano_base": [
   -64,
   36,
   -306
  ],
  "lava_parkour.lava_parkour": [
   62,
   36,
   -282
  ],
  "mansion.mansion_door": [
   205,
   36,
   -187
  ],
  "mansion.pool": [
   205,
   36,
   -223
  ],
  "ice.igloo": [
   244,
   36,
   0
  ],
  "ice_tower.ice_tower": [
   298,
   36,
   -32
  ],
  "ocean.dock": [
   200,
   36,
   95
  ],
  "ocean.underwater_base": [
   200,
   25,
   187
  ],
  "escape.escape_room": [
   0,
   36,
   198
  ],
  "rainbow_parkour.rainbow_parkour": [
   -44,
   36,
   230
  ],
  "maze.maze": [
   44,
   36,
   238
  ],
  "desert.pyramid_door": [
   -205,
   36,
   174
  ],
  "oasis.oasis": [
   -247,
   36,
   184
  ],
  "jungle.treehouses": [
   -254,
   36,
   0
  ],
  "temple.temple_door": [
   -308,
   36,
   0
  ],
  "sky.sky_house": [
   -205,
   82,
   -270
  ],
  "sky.sky_tower": [
   -205,
   36,
   -196
  ]
 },
 "puzzles": [
  {
   "id": "mansion_vault",
   "kind": "sequence",
   "gate": [
    224,
    48,
    -207,
    226,
    50,
    -207
   ],
   "code": [
    "red",
    "lime",
    "blue"
   ],
   "buttons": [
    {
     "color": "red",
     "pos": [
      220,
      49,
      -204
     ]
    },
    {
     "color": "yellow",
     "pos": [
      221,
      49,
      -204
     ]
    },
    {
     "color": "lime",
     "pos": [
      222,
      49,
      -204
     ]
    },
    {
     "color": "blue",
     "pos": [
      223,
      49,
      -204
     ]
    },
    {
     "color": "purple",
     "pos": [
      224,
      49,
      -204
     ]
    }
   ],
   "lamps": [
    [
     224,
     51,
     -207
    ],
    [
     225,
     51,
     -207
    ],
    [
     226,
     51,
     -207
    ]
   ],
   "lampOff": "minecraft:quartz_block",
   "area": [
    [
     219,
     47,
     -211
    ],
    [
     231,
     53,
     -199
    ]
   ]
  },
  {
   "id": "escape_1",
   "kind": "button",
   "gate": [
    -1,
    36,
    219,
    1,
    38,
    219
   ],
   "buttons": [
    {
     "pos": [
      4,
      36,
      217
     ]
    }
   ],
   "lamps": [],
   "area": [
    [
     8,
     35,
     219
    ],
    [
     -8,
     42,
     209
    ]
   ]
  },
  {
   "id": "escape_2",
   "kind": "sequence",
   "gate": [
    -1,
    36,
    229,
    1,
    38,
    229
   ],
   "code": [
    "red",
    "yellow",
    "blue"
   ],
   "buttons": [
    {
     "color": "blue",
     "pos": [
      6,
      37,
      227
     ]
    },
    {
     "color": "red",
     "pos": [
      6,
      37,
      226
     ]
    },
    {
     "color": "lime",
     "pos": [
      6,
      37,
      224
     ]
    },
    {
     "color": "yellow",
     "pos": [
      6,
      37,
      223
     ]
    },
    {
     "color": "purple",
     "pos": [
      6,
      37,
      222
     ]
    }
   ],
   "lamps": [
    [
     4,
     37,
     228
    ],
    [
     0,
     37,
     228
    ],
    [
     -4,
     37,
     228
    ]
   ],
   "lampOff": "minecraft:black_concrete",
   "area": [
    [
     8,
     35,
     229
    ],
    [
     -8,
     42,
     219
    ]
   ]
  },
  {
   "id": "escape_3",
   "kind": "levers",
   "gate": [
    -1,
    36,
    239,
    1,
    38,
    239
   ],
   "levers": [
    {
     "pos": [
      6,
      36,
      232
     ],
     "want": true
    },
    {
     "pos": [
      2,
      36,
      232
     ],
     "want": false
    },
    {
     "pos": [
      -2,
      36,
      232
     ],
     "want": true
    },
    {
     "pos": [
      -6,
      36,
      232
     ],
     "want": true
    }
   ],
   "lamps": [],
   "area": [
    [
     8,
     35,
     239
    ],
    [
     -8,
     42,
     229
    ]
   ]
  },
  {
   "id": "pyramid",
   "kind": "all_buttons",
   "gate": [
    -206,
    30,
    199,
    -204,
    32,
    199
   ],
   "buttons": [
    {
     "pos": [
      -188,
      37,
      199
     ]
    },
    {
     "pos": [
      -222,
      37,
      201
     ]
    },
    {
     "pos": [
      -206,
      37,
      217
     ]
    },
    {
     "pos": [
      -207,
      48,
      202
     ]
    }
   ],
   "lamps": [
    [
     -202,
     41,
     208
    ],
    [
     -204,
     41,
     208
    ],
    [
     -206,
     41,
     208
    ],
    [
     -208,
     41,
     208
    ]
   ],
   "lampOff": "minecraft:chiseled_sandstone",
   "area": [
    [
     -183,
     25,
     222
    ],
    [
     -227,
     57,
     178
    ]
   ]
  },
  {
   "id": "temple",
   "kind": "levers",
   "gate": [
    -336,
    36,
    -1,
    -336,
    38,
    1
   ],
   "levers": [
    {
     "pos": [
      -330,
      37,
      9
     ],
     "want": true
    },
    {
     "pos": [
      -321,
      37,
      -13
     ],
     "want": true
    },
    {
     "pos": [
      -333,
      42,
      -7
     ],
     "want": true
    }
   ],
   "lamps": [
    [
     -336,
     40,
     2
    ],
    [
     -336,
     40,
     0
    ],
    [
     -336,
     40,
     -2
    ]
   ],
   "lampOff": "minecraft:mossy_stone_bricks",
   "area": [
    [
     -340,
     34,
     14
    ],
    [
     -312,
     47,
     -14
    ]
   ]
  }
 ],
 "traps": [
  {
   "id": "free_diamonds",
   "plate": [
    19,
    36,
    54
   ],
   "floor": [
    16,
    35,
    52,
    22,
    35,
    58
   ]
  }
 ],
 "luckySpots": [
  [
   -33,
   36,
   68
  ],
  [
   -30,
   36,
   68
  ],
  [
   -27,
   36,
   68
  ],
  [
   -24,
   36,
   68
  ],
  [
   -21,
   36,
   68
  ],
  [
   -18,
   36,
   68
  ],
  [
   -15,
   36,
   68
  ],
  [
   -33,
   36,
   65
  ],
  [
   -30,
   36,
   65
  ],
  [
   -27,
   36,
   65
  ],
  [
   -24,
   36,
   65
  ],
  [
   -21,
   36,
   65
  ],
  [
   -18,
   36,
   65
  ],
  [
   -15,
   36,
   65
  ],
  [
   -33,
   36,
   62
  ],
  [
   -30,
   36,
   62
  ],
  [
   -27,
   36,
   62
  ],
  [
   -24,
   36,
   62
  ],
  [
   -21,
   36,
   62
  ],
  [
   -18,
   36,
   62
  ],
  [
   -15,
   36,
   62
  ],
  [
   -33,
   36,
   59
  ],
  [
   -30,
   36,
   59
  ],
  [
   -27,
   36,
   59
  ],
  [
   -24,
   36,
   59
  ],
  [
   -21,
   36,
   59
  ],
  [
   -18,
   36,
   59
  ],
  [
   -15,
   36,
   59
  ],
  [
   -33,
   36,
   56
  ],
  [
   -30,
   36,
   56
  ],
  [
   -27,
   36,
   56
  ],
  [
   -24,
   36,
   56
  ],
  [
   -21,
   36,
   56
  ],
  [
   -18,
   36,
   56
  ],
  [
   -15,
   36,
   56
  ],
  [
   -33,
   36,
   53
  ],
  [
   -30,
   36,
   53
  ],
  [
   -27,
   36,
   53
  ],
  [
   -24,
   36,
   53
  ],
  [
   -21,
   36,
   53
  ],
  [
   -18,
   36,
   53
  ],
  [
   -15,
   36,
   53
  ],
  [
   -33,
   36,
   50
  ],
  [
   -30,
   36,
   50
  ],
  [
   -27,
   36,
   50
  ],
  [
   -24,
   36,
   50
  ],
  [
   -21,
   36,
   50
  ],
  [
   -18,
   36,
   50
  ],
  [
   -15,
   36,
   50
  ]
 ],
 "ground": 35
};
