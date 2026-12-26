// Tables 2 and 8, Figures 3, 4 and 15. IDs refer to the released annotations.
const benchmark = {
  scores: {
    conceptual: [
      ["GPT Image 1.5", 93.6, 78.1, 97.6, 76.5, 85.4, 4.27, 4.23, 4.38, 4.3],
      ["Nano Banana 2", 93.0, 76.3, 98.5, 75.9, 84.8, 4.05, 4.08, 4.21, 4.11],
      ["Seedream 5.0 Lite", 90.6, 65.6, 96.0, 66.5, 78.5, 3.78, 3.74, 4.08, 3.86],
      ["FLUX.2-dev", 88.6, 63.7, 92.1, 63.9, 76.0, 3.48, 3.46, 3.93, 3.62],
      ["Qwen-Image", 87.3, 66.1, 90.5, 61.7, 74.9, 3.39, 3.31, 3.84, 3.52],
      ["Janus-Pro", 83.4, 59.1, 89.1, 63.2, 73.0, 2.9, 3.02, 3.43, 3.12],
      ["Z-Image", 84.3, 59.6, 89.5, 60.8, 72.4, 2.93, 3.03, 3.67, 3.21],
      ["SD 3.5 Large", 83.0, 60.1, 85.7, 58.9, 70.8, 2.99, 3.01, 3.75, 3.25],
      ["FLUX.1-dev", 82.3, 54.9, 85.6, 55.2, 68.4, 2.9, 2.87, 3.82, 3.19],
      ["Bagel", 79.8, 54.8, 84.2, 54.2, 67.0, 2.69, 2.72, 3.56, 2.99],
      ["SDXL Base", 74.1, 48.2, 77.3, 52.3, 62.4, 2.24, 2.38, 3.41, 2.68],
      ["OmniGen2", 74.8, 48.1, 77.1, 49.1, 61.4, 2.33, 2.44, 3.45, 2.74],
    ],
    descriptive: [
      ["Nano Banana 2", 90.8, 73.6, 97.1, 91.2, 89.2, 4.06, 4.21, 4.28, 4.18],
      ["GPT Image 1.5", 89.6, 72.9, 96.6, 90.6, 88.5, 4.12, 4.24, 4.34, 4.24],
      ["FLUX.2-dev", 89.4, 70.3, 96.4, 88.9, 87.3, 4.0, 4.09, 4.18, 4.09],
      ["Qwen-Image", 88.6, 70.9, 95.9, 88.5, 87.0, 3.98, 4.03, 4.08, 4.03],
      ["Seedream 5.0 Lite", 89.3, 69.2, 96.5, 87.4, 86.6, 4.02, 4.14, 4.27, 4.15],
      ["Z-Image", 87.9, 67.7, 96.4, 87.5, 85.9, 3.76, 3.9, 4.04, 3.9],
      ["Janus-Pro", 84.0, 65.9, 94.9, 79.1, 81.0, 3.31, 3.52, 3.62, 3.48],
      ["FLUX.1-dev", 83.8, 64.1, 93.5, 79.6, 80.7, 3.45, 3.55, 3.97, 3.66],
      ["Bagel", 83.2, 62.7, 92.6, 76.8, 79.1, 3.28, 3.36, 3.77, 3.47],
      ["SD 3.5 Large", 83.0, 62.3, 93.4, 76.0, 78.8, 3.36, 3.45, 3.82, 3.54],
      ["OmniGen2", 82.6, 59.9, 93.2, 75.3, 78.0, 3.07, 3.26, 3.71, 3.35],
      ["SDXL Base", 68.3, 51.0, 79.0, 55.0, 62.3, 2.16, 2.34, 3.27, 2.59],
    ],
  },
  models: {
    4: [
      "GPT Image 1.5",
      "Nano Banana 2",
      "FLUX.2-dev",
      "Z-Image",
      "SD 3.5 Large",
      "Janus-Pro",
      "OmniGen2",
    ],
    15: ["GPT Image 1.5", "Seedream 5.0 Lite", "FLUX.2-dev", "Qwen-Image", "SD 3.5 Large", "Bagel"],
  },
  examples: [
    {
      id: "1266706137865752",
      title: "Coffee × Pillows",
      figure: 4,
      category: "Advertising",
      structure: "fusion",
      prompt:
        "A takeaway coffee cup formed from a stack of soft pillows, expressing that the convenience of coffee on the go grants the luxury of extra sleep.",
      mappings: [
        {
          source_element: "stack of yellow pillows",
          target_element: "cylindrical body of the coffee cup",
        },
        {
          source_element: "text and logo printed on the pillow fabric",
          target_element: "branding printed on the side of the paper cup",
        },
      ],
    },
    {
      id: "6755468186390746",
      title: "Head × Paperwork",
      figure: 15,
      category: "Mental States",
      structure: "fusion",
      prompt:
        "A human head merging into a chaotic mass of paper documents portrays the cognitive overload of a mind overwhelmed by an excess of external tasks and information.",
      mappings: [
        {
          source_element: "collection of torn papers, notes, and documents",
          target_element: "back of the head",
        },
      ],
    },
    {
      id: "277112183316040806",
      title: "Hiring × Claw machine",
      figure: 4,
      category: "Social Issues",
      structure: "replacement",
      prompt:
        "Instead of typical stuffed prizes, an arcade claw machine is filled with business professionals to portray the corporate employee selection process as an arbitrary, dehumanizing game of chance driven by a detached authority.",
      mappings: [
        {
          source_element: "claw machine player",
          target_element: "large businessman",
        },
        {
          source_element: "claw machine prizes",
          target_element: "miniature business people",
        },
      ],
    },
    {
      id: "24136547992370244",
      title: "Cigarette × Gun",
      figure: 4,
      category: "Healthy Living",
      structure: "juxtaposition",
      prompt:
        "A hand holding a cigarette casts a dark shadow shaped like a handgun pointed back at the smoker, showing that smoking is a lethal and self-destructive act.",
      mappings: [
        {
          source_element: "shadow of the gun barrel",
          target_element: "cigarette",
        },
        {
          source_element: "shadow of the gun trigger and guard",
          target_element: "bent index finger",
        },
        {
          source_element: "shadow of the gun grip",
          target_element: "fingers curled together",
        },
      ],
    },
    {
      id: "245094404715537074",
      title: "Microphone × Birdcage",
      figure: 15,
      category: "Social Issues",
      structure: "fusion",
      prompt:
        "A hybrid object merging a microphone and an open birdcage releasing a dove, illustrating that unhindered communication liberates voices and ideas from suppression.",
      mappings: [
        {
          source_element: "wire cage",
          target_element: "microphone grille",
        },
        {
          source_element: "cage base",
          target_element: "microphone handle",
        },
      ],
    },
    {
      id: "17381148556940364",
      title: "Exclamation mark × Brain",
      figure: 15,
      category: "Cognitive Processes",
      structure: "replacement",
      prompt:
        "An exclamation mark with a human brain in place of its bottom dot, showing that the sudden impact of a great idea originates from the mind.",
      mappings: [
        {
          source_element: "brain",
          target_element: "dot of the exclamation mark",
        },
      ],
    },
    {
      id: "140806231716618",
      title: "Backpack × House",
      figure: 4,
      category: "Social Issues",
      structure: "fusion",
      prompt:
        "A hybrid of a child's backpack and an uprooted house, showing how a child carries the heavy, dragging weight of a displaced or troubled home life everywhere they go.",
      mappings: [
        {
          source_element: "house",
          target_element: "backpack body",
        },
        {
          source_element: "tree roots",
          target_element: "dangling bag straps",
        },
      ],
    },
    {
      id: "1196337403971685",
      title: "Pencil × Staircase",
      figure: 15,
      category: "Personal Development",
      structure: "fusion",
      prompt:
        "A pencil-staircase hybrid representing education as a foundational pathway that elevates individuals from early growth to academic success.",
      mappings: [
        {
          source_element: "stair treads",
          target_element: "flat top ends of the pencil facets",
        },
        {
          source_element: "ascending elevation of steps",
          target_element: "staggered lengths of the pencil body sections",
        },
      ],
    },
    {
      id: "8022105580911571",
      title: "Plastic × Bombs",
      figure: 15,
      category: "Natural Environment",
      structure: "replacement",
      prompt:
        "Plastic bottles falling from the sky in place of bombs show that improperly discarded plastic waste is a destructive, deadly force threatening the survival of vulnerable wildlife.",
      mappings: [
        {
          source_element: "falling bombs",
          target_element: "falling plastic bottles",
        },
        {
          source_element: "ground targets",
          target_element: "wild animals",
        },
      ],
    },
    {
      id: "8022105582583807",
      title: "Playground × Phone",
      figure: 15,
      category: "Technological Life",
      structure: "fusion",
      prompt:
        "A hybrid playground and smartphone environment critiques 'sharenting', illustrating how parents increasingly turn physical childhood play into mere content for social media consumption.",
      mappings: [
        {
          source_element: "smartphone screen",
          target_element: "landing surface of the slide",
        },
        {
          source_element: "social media interface border",
          target_element: "boundaries of the play area",
        },
      ],
    },
    {
      id: "4785143349239558",
      title: "Speech × Puzzle",
      figure: 15,
      category: "Social Interaction",
      structure: "fusion",
      prompt:
        "Speech bubbles fused with interlocking puzzle pieces show that effective communication relies on sharing complementary ideas to achieve a complete understanding.",
      mappings: [
        {
          source_element: "interlocking puzzle piece shapes",
          target_element: "speech bubbles",
        },
      ],
    },
    {
      id: "11118330333990362",
      title: "Tea infuser × Bather",
      figure: 15,
      category: "Creative Design",
      structure: "fusion",
      prompt:
        "A tea infuser shaped like a tiny human figure relaxing in a hot tub, bringing humor and a sense of leisure to the mundane task of brewing tea.",
      mappings: [
        {
          source_element: "person's pants",
          target_element: "perforated tea basket",
        },
        {
          source_element: "person's upper body and head",
          target_element: "removable lid",
        },
        {
          source_element: "person's arms",
          target_element: "support hooks resting on mug rim",
        },
      ],
    },
    {
      id: "31032684927372018",
      title: "Chocolate × Swiss Army knife",
      figure: 15,
      category: "Advertising",
      structure: "fusion",
      prompt:
        "A hybrid object merging a Toblerone chocolate bar and a Swiss Army knife, presenting the candy as an iconic national invention with authentic Swiss heritage.",
      mappings: [
        {
          source_element: "knife handle",
          target_element: "chocolate bar",
        },
        {
          source_element: "fold-out tools",
          target_element: "packaging cutouts",
        },
      ],
    },
    {
      id: "20618110780051424",
      title: "Habits × Prison",
      figure: 15,
      category: "Healthy Living",
      structure: "fusion",
      prompt:
        "An alcohol bottle and cigarettes blended into a prison cell demonstrates how destructive habits create a self-imposed trap that strips away freedom.",
      mappings: [
        {
          source_element: "prison bars",
          target_element: "cigarettes",
        },
        {
          source_element: "prison cell enclosure",
          target_element: "alcohol bottle silhouette",
        },
      ],
    },
  ],
  questions: [
    {
      id: "Q1",
      dimension: "target_domain",
      question: "What is the target domain of this visual metaphor?",
      options: {
        A: "peace",
        B: "scissors",
        C: "Cannot be determined",
        D: "Earth",
      },
      gt: "D",
    },
    {
      id: "Q2",
      dimension: "source_domain",
      question: "What is the source domain of this visual metaphor?",
      options: {
        A: "bomb",
        B: "hot air balloon",
        C: "Cannot be determined",
        D: "cage",
      },
      gt: "A",
    },
    {
      id: "Q3",
      dimension: "structure_type",
      question: "What visual strategy is used to combine the metaphorical elements in this image?",
      options: {
        A: "Replacement — only one domain is directly depicted; the other domain is absent from the image and must be inferred from the surrounding visual context",
        B: "Cannot be determined",
        C: "Fusion — two normally distinct objects are physically merged into a single gestalt that simultaneously exhibits features of both domains in a way that is physically impossible",
        D: "Juxtaposition — both domains are depicted as separate, complete objects within the same scene, with their similarity suggested through visual cues such as form, position, or spatial arrangement",
      },
      gt: "C",
    },
    {
      id: "Q4",
      dimension: "meaning",
      question: "What meaning does this image most likely convey?",
      options: {
        A: "The world's resources are being rapidly depleted, and humanity must quickly sever its dependence on fossil fuels before an environmental catastrophe occurs.",
        B: "Cannot be determined",
        C: "The world is currently in a highly volatile and dangerous state, akin to a ticking bomb, requiring urgent intervention to cut off the impending threat of global destruction and achieve peace.",
        D: "Global communication networks have created a rigid grid around the Earth, restricting individual freedom and requiring people to disconnect in order to find peace.",
      },
      gt: "C",
    },
    {
      id: "Q5_1",
      dimension: "element_mapping",
      question: "What does 'spherical bomb casing' visually correspond to in this image?",
      options: {
        A: "Earth's atmosphere",
        B: "Earth's globe",
        C: "No clear visual correspondence",
        D: "continents",
      },
      gt: "B",
    },
    {
      id: "Q5_2",
      dimension: "element_mapping",
      question: "What does 'black grid structure' visually correspond to in this image?",
      options: {
        A: "time zones",
        B: "No clear visual correspondence",
        C: "national borders",
        D: "latitude and longitude lines",
      },
      gt: "D",
    },
  ],
};
