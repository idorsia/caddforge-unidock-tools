"""Optional integration with the current public CADDForge UniDock workflow."""
from pathlib import Path
import shutil

import pytest


@pytest.mark.skipif(any(shutil.which(command) is None for command in
                       ("unidocktools", "pdb4amber", "reduce")),
                    reason="Installed Uni-Dock Tools and AmberTools are required")
def test_caddforge_receptor_preparation_uses_installed_cli(tmp_path: Path) -> None:
    """Run the real CADDForge PDB-to-PDBQT path without subprocess mocks."""
    workflow_module = pytest.importorskip("cadd_docking.unidock.workflow")
    fixtures = Path(__file__).parent / "inputs"
    config = workflow_module.UniDockConfig(
        receptor_path=fixtures / "protein.pdb",
        ligand_path=fixtures / "Imatinib.sdf",
        center_x=-15.0, center_y=-28.0, center_z=-3.0,
    )
    workflow = workflow_module.UniDockWorkflow(config)
    prepared = workflow._prepare_receptor_if_needed(
        tmp_path, tmp_path / "stdout.log", tmp_path / "stderr.log")
    assert prepared == tmp_path / "prepared" / config.prepared_receptor_filename
    lines = prepared.read_text().splitlines()
    atoms = [line for line in lines if line.startswith(("ATOM", "HETATM"))]
    assert len(atoms) > 100
    assert all(len(line) >= 78 and line[77:].strip() for line in atoms)
