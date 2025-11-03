import asyncio
from datetime import datetime

from app.core.database import AsyncSessionLocal
from app.domain.entities.branch import Branch
from app.infrastructure.repositories.branch_repository_impl import BranchRepositoryImpl
from app.infrastructure.repositories.user_repository_impl import UserRepositoryImpl


class BranchSeeder:
    def __init__(self):
        self.branches_data = [
            {
                "name": "Sucursal Matriz",
                "address": "Dirección Principal - Ciudad Principal",
            },
            {
                "name": "Sucursal Norte",
                "address": "Zona Norte - Ciudad Secundaria",
            }
        ]

    async def seed_branches(self):
        """Create initial branches"""
        async with AsyncSessionLocal() as session:
            branch_repository = BranchRepositoryImpl(session)
            user_repository = UserRepositoryImpl(session)
            
            created_branches = []
            
            # Create branches
            for branch_data in self.branches_data:
                # Check if branch already exists
                existing_branch = await branch_repository.get_by_name(branch_data["name"])
                if existing_branch:
                    print(f"✓ Sucursal '{branch_data['name']}' ya existe")
                    created_branches.append(existing_branch)
                    continue
                
                # Create new branch
                branch = Branch(
                    name=branch_data["name"],
                    address=branch_data["address"],
                    is_active=True,
                    created_at=datetime.utcnow()
                )
                
                created_branch = await branch_repository.create(branch)
                created_branches.append(created_branch)
                print(f"✓ Creada sucursal: {created_branch.name}")
            
            # Assign all existing users to the main branch
            if created_branches:
                matriz_branch = created_branches[0]  # First branch is "Sucursal Matriz"
                
                # Get all existing users
                users_result = await user_repository.get_paginated(
                    page=1, 
                    limit=1000,  # Get all users
                    include_deleted=False
                )
                
                users = users_result["users"]
                
                if users:
                    print(f"Asignando {len(users)} usuarios existentes a {matriz_branch.name}...")
                    
                    for user in users:
                        try:
                            success = await branch_repository.add_user_to_branch(
                                user.id, matriz_branch.id
                            )
                            if success:
                                print(f"  ✓ Usuario {user.username} asignado a {matriz_branch.name}")
                            else:
                                print(f"  - Usuario {user.username} ya estaba asignado a {matriz_branch.name}")
                        except Exception as e:
                            print(f"  ✗ Error asignando usuario {user.username}: {e}")
                
            await session.commit()
            print(f"🎉 Seeding completado. {len(created_branches)} sucursales disponibles.")


async def main():
    """Run the seeder"""
    seeder = BranchSeeder()
    await seeder.seed_branches()


if __name__ == "__main__":
    asyncio.run(main())